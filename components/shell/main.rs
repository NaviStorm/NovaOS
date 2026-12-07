#![no_std]
#![no_main]
extern crate alloc;
use nova_cli::{console, fileapi::Client, runtime as rt, tty};
#[allow(dead_code)]
#[path = "../../novaOS/abi/instances.rs"]
mod instances;
#[allow(dead_code)]
#[path = "../../novaOS/abi/service_process.rs"]
mod service_process;
mod aliases;
mod builtins;
mod capabilities;
mod completion;
mod doc_options;
mod executor;
mod glob;
mod history;
mod input;
mod manual;
mod screen_input;
mod lexer;
mod line_editor;
mod parser;
mod paths;
mod script;
mod journal;
mod services;
mod netctl;
mod netctl_command;
#[cfg(feature = "transactions-t3-probe")]
mod transactions_probe;
#[cfg(feature = "transactions-t5-probe")]
#[path = "../../novaOS/tests/novafs_t5/client.rs"]
mod transactions_t5_probe;
#[cfg(feature = "transactions-t4-replay")]
#[path = "../../novaOS/tests/novafs_t4/client.rs"]
mod recovery_probe;
mod vi;

fn error_text(lang: nova_cli::documentation::Language, code: u64, legacy: bool) -> alloc::string::String {
    if legacy { return alloc::format!("erreur : {}\n", console::reason(code)); }
    if lang == nova_cli::documentation::Language::French {
        return alloc::format!("erreur : {} ({code})\n", console::reason(code));
    }
    let reason = match code {
        rt::BAD_ARGUMENT => "invalid argument", rt::LIMIT => "limit reached",
        rt::DENIED => "access denied", rt::NO_MEMORY => "out of memory",
        rt::CLOSED | rt::REVOKED => "capability revoked",
        nova_cli::protocol::NOT_FOUND => "not found",
        nova_cli::protocol::FULL => "volume full",
        nova_cli::protocol::UNCERTAIN => "publication uncertain",
        nova_cli::protocol::IO => "I/O error",
        _ => "operation failed",
    };
    alloc::format!("error: {reason} ({code})\n")
}

fn session() -> rt::Result<()> {
    let config = rt::config(1);
    #[cfg(feature = "transactions-t3-probe")]
    if config == 0x7433616c {
        return transactions_probe::alias();
    }
    let network_console = config == 0x4e434653;
    let hid_offline = cfg!(feature = "nsh-hid-6e") && matches!(config, 0x6e00 | 0x6e01);
    let mounted_focus = cfg!(feature = "nsh-novafs-6f") && matches!(config, 0x6f00 | 0x6f01);
    let focused = hid_offline || mounted_focus;
    let offline = network_console || hid_offline;
    let mut fs = if offline { Client::without_volume() } else { Client::new()? };
    let test = rt::config(1) == 42;
    let mark = |text: &[u8]| {
        if test {
            rt::call(rt::DEBUG_WRITE, text.as_ptr() as u64, text.len() as u64, 0);
        }
    };
    mark(b"ech debut");
    if !offline {
        fs.mount()?;
    }
    #[cfg(feature = "transactions-t3-probe")]
    if mounted_focus {
        transactions_probe::run(&mut fs)?;
        #[cfg(feature = "transactions-t5-probe")]
        transactions_t5_probe::run(&mut fs)?;
    }
    #[cfg(feature = "transactions-t4-replay")]
    if mounted_focus {
        recovery_probe::run(&mut fs)?;
    }
    mark(b"ech montage-cli");
    if test && rt::call(tty::SPAWN, u64::MAX, 0, 0).status != rt::BAD_ARGUMENT {
        return Err(rt::REFUSED);
    }
    let mut frame = script::Frame::default();
    let mut history = history::History::configured()?;
    let mut input = input::Input::default();
    #[cfg(feature = "nsh-hid-6e")]
    if focused {
        let fr = config & 1 != 0;
        frame.set_language(fr)?;
        input = input::Input::focused(fr, mounted_focus.then(|| rt::config(3)))?;
    }
    let exit = loop {
        if test {
            console::edit(2)?;
        }
        let input_line = line_editor::line(&mut input, &history, &mut fs, &frame.aliases, "nsh> ", false);
        let result = (|| {
            let mut source = input_line?;
            // Literal arguments stay out of the focused history unless their owner
            // explicitly marks this line as public. Multiline input is never recorded.
            let record = !focused || (!input.private && (input.remember ||
                builtins::FOCUSED_COMMANDS.split_whitespace().any(|name| source.trim() == name)));
            let mut multiline = false;
            if !focused { history.remember(&source)?; }
            let program = loop {
                match parser::parse(&source) {
                    Ok(p) => break p,
                    Err(parser::Error::Incomplete) => {
                        multiline = true;
                        let private = input.private;
                        let more = line_editor::line(
                            &mut input,
                            &history,
                            &mut fs,
                            &frame.aliases,
                            "...> ",
                            private,
                        )?;
                        if source.len() + 1 + more.len() > lexer::SOURCE_MAX {
                            return Err(rt::LIMIT);
                        }
                        source.push('\n');
                        source.push_str(&more);
                    }
                    Err(e) => return Err(e.status()),
                }
            };
            if focused && record && !multiline { history.remember(&source)?; }
            let mut engine = script::Engine::new(&mut fs, test, &history)?;
            #[cfg(feature = "nsh-hid-6e")]
            if focused { engine.input = Some(&mut input); }
            let result = engine.list(&mut frame, &program, 0, 0);
            if let Err(code) = result {
                if focused { return Err(code); }
                frame.status = code;
                console::write(
                    tty::ERROR,
                    &alloc::format!("erreur : {}\n", console::reason(code)),
                )?;
                return Ok(script::Flow::Status(code));
            }
            result
        })();
        match result {
            Ok(script::Flow::Exit(n)) => break n,
            Ok(_) => (),
            Err(rt::CANCELLED) if focused => { frame.status = 130; }
            Err(line_editor::END_OF_INPUT) if focused || network_console => break 0,
            Err(e) if focused && input.terminal_failed() => {
                console::write(tty::ERROR, frame.language().select(
                    "Keyboard unavailable. Pending input discarded.\n",
                    "Clavier indisponible. Saisie en cours abandonnée.\n",
                ))?;
                if mounted_focus { fs.close(0)?; }
                return if matches!(e, rt::CLOSED | rt::REVOKED | rt::DENIED) { Ok(()) } else { Err(e) };
            }
            Err(e) if focused => {
                frame.status = e;
                console::write(tty::ERROR, &error_text(frame.language(), e, false))?;
            }
            Err(e) => {
                frame.status = e;
                console::write(
                    tty::ERROR,
                    &alloc::format!("saisie refusée : {}\n", console::reason(e)),
                )?;
            }
        }
    };
    if rt::config(11) != 0 {
        // Le seul lanceur de cette session ferme son portefeuille avant le volume
        // qui assure la purge des vues privées. Le noyau authentifie l'appelant.
        rt::value(rt::call(instances::SERVICE_PROCESS, service_process::DRAIN, 0, 0))?;
    }
    if focused {
        console::write(tty::OUTPUT, frame.language().select("Session closed.\n", "Session fermée.\n"))?;
    }
    if network_console {netctl::close()?;}
    if !offline { fs.close(0)?; }
    if exit != 0 {
        return Err(exit);
    }
    Ok(())
}
// Sûreté : appelé exclusivement par le point d'entrée de cet ELF avec sa pile privée.
#[unsafe(no_mangle)]
extern "C" fn run() -> ! {
    rt::exit(session().err().unwrap_or(0))
}
