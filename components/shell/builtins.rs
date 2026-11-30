use alloc::string::String;
use nova_cli::{fileapi::Client, protocol as w, runtime as rt};
pub const COMMANDS: &str = "[ alias break cat cd clear continue cp df echo exit export false head help history journal ls man mkdir more mv netctl nsh ps pwd resolve return rm rmdir service tail test top touch true unalias unset vi wc";
/// Session with no storage, service manager, raw console input or launcher capability.
pub const FOCUSED_COMMANDS: &str = "[ alias break clear continue echo exit export false help history man netctl nsh resolve return test true unalias unset";
pub fn available(fs: &Client) -> &'static str {
    if fs.has_ports() { COMMANDS } else { FOCUSED_COMMANDS }
}
pub fn completes(name: &str, mounted: bool) -> bool {
    mounted || FOCUSED_COMMANDS.split_whitespace().any(|enabled| enabled == name)
        || nova_cli::command::Program::named(name, false).is_some()
}
pub fn focused_help(lang: nova_cli::documentation::Language) -> rt::Result<()> {
    nova_cli::console::write(nova_cli::tty::OUTPUT, lang.select(
        "Tab completes a command. Up/Down recall history. Ctrl+C cancels, Ctrl+D ends an empty prompt, Ctrl+L redraws.\nCtrl+O at an empty prompt hides input. Ctrl+R marks a line public for recall. File utilities accept --help and --version.\n",
        "Tab complète une commande. Haut/Bas rappellent l’historique. Ctrl+C annule, Ctrl+D ferme une invite vide, Ctrl+L redessine.\nCtrl+O sur invite vide masque la saisie. Ctrl+R marque une ligne publique à mémoriser. Les utilitaires de fichiers acceptent --help et --version.\n",
    ))
}
pub fn console_action(action: u64) -> rt::Result<()> {
    use nova_cli::tty;
    rt::value(rt::call(tty::CONSOLE, tty::SCREEN.into(), action, 0)).map(|_| ())
}
pub fn cd(fs: &mut Client, args: &[String]) -> rt::Result<()> {
    let path = match args {
        [path] => path,
        [sep, path] if sep == "--" => path,
        _ => {
            return Err(rt::BAD_ARGUMENT);
        }
    };
    if option_env!("NOVA_DOC_TRACE") == Some("1") {
        nova_cli::console::write(nova_cli::tty::ERROR, "DOC-CD RESOLVE\n")?;
    }
    let path = super::paths::resolve(fs, path)?;
    let dir = fs.directory(0, path.as_bytes(), w::DIR_ALL)?;
    let changed = fs.simple(w::CHDIR, dir);
    let closed = fs.simple(w::DIR_CLOSE, dir);
    changed.and(closed).map(|_| ())
}

pub fn monitor(interactive: bool) -> rt::Result<()> {
    use nova_cli::{console, tty};
    if interactive {
        console_action(tty::ENTER_SCREEN)?;
    }
    let result = (|| loop {
        if interactive {
            rt::value(rt::call(
                tty::CONSOLE,
                tty::SCREEN.into(),
                tty::POSITION,
                (1 << 16) | 1,
            ))?;
        }
        console::write(tty::OUTPUT, "PID  ROLE  ETAT  MEMOIRE PRIVEE (Kio)\n")?;
        for index in 0..2 {
            let mut sample = [0u64; 3];
            if option_env!("NOVA_DOC_TRACE") == Some("1") {
                console::write(tty::ERROR, "DOC-SAMPLE\n")?;
            }
            let present = rt::value(rt::call(
                tty::PROCESS_SAMPLE,
                index,
                sample.as_mut_ptr() as u64,
                tty::SAMPLE_BYTES as u64,
            ))?;
            if present != 0 {
                let role = if index == 0 { "nsh" } else { "enfant" };
                let state = if sample[1] == 0 { "terminé" } else { "vivant" };
                if interactive {
                    console_action(tty::ERASE_EOL)?;
                }
                console::write(
                    tty::OUTPUT,
                    &alloc::format!("{}  {role}  {state}  {}\n", sample[0], sample[2] * 4),
                )?;
            }
        }
        if !interactive {
            return Ok(());
        }
        console_action(tty::ERASE_EOL)?;
        console::write(tty::OUTPUT, "q pour quitter")?;
        match rt::value(rt::call(
            tty::CONSOLE,
            tty::SCREEN.into(),
            tty::READ_TIMED,
            100,
        )) {
            Ok(113 | 27 | 3) => return Ok(()),
            Ok(_) | Err(rt::TIMED_OUT) => (),
            Err(e) => return Err(e),
        }
    })();
    if interactive {
        console_action(tty::LEAVE_SCREEN)?;
    }
    result
}
