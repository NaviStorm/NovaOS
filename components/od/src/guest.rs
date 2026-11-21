//! Adaptateur ABI native : lecture via le client autorisé, aucun accès POSIX.
use crate::{
    args::{self, Action},
    docs, engine,
};
use alloc::{format, string::String, vec::Vec};
use nova_cli::runtime as rt;
use nova_exec_client::Launch;
fn printable(b: u8) -> bool {
    (32..127).contains(&b)
}
fn execute(launch: &Launch) -> rt::Result<()> {
    let raw = launch
        .argv
        .iter()
        .map(|s| args::Arg(s.as_bytes().to_vec()))
        .collect();
    let action = args::parse(raw, printable).map_err(|e| {
        let _ = launch.write_stderr(format!("od: {e}\n").as_bytes());
        1u64
    })?;
    let mut opt = match action {
        Action::Help(diagnostics) => {
            for message in diagnostics {
                launch.write_stderr(format!("od: {message}\n").as_bytes())?;
            }
            return launch.write_stdout(docs::help(launch.french).as_bytes());
        }
        Action::Version(diagnostics) => {
            for message in diagnostics {
                launch.write_stderr(format!("od: {message}\n").as_bytes())?;
            }
            return launch.write_stdout(docs::version(launch.french).as_bytes());
        }
        Action::Run(o) => o,
    };
    for w in &opt.warnings {
        launch.write_stderr(format!("od: {w}\n").as_bytes())?;
    }
    let mut pending = Vec::new();
    if opt.strings.is_none() {
        pending
            .try_reserve_exact(opt.c.width)
            .map_err(|_| rt::NO_MEMORY)?;
    }
    let mut previous = Vec::new();
    let mut repeated = false;
    let mut pos = opt.skip;
    let mut text = String::new();
    let mut string = Vec::new();
    let mut start = pos;
    let mut failed = false;
    for file in &opt.files {
        let result = launch.with_input(&file.0, |read| {
            let mut buffer = [0; 1024];
            loop {
                let wanted = opt.skip.saturating_add(opt.limit).min(buffer.len() as u64) as usize;
                if wanted == 0 {
                    break;
                }
                let request = if file.0 == b"-" {
                    wanted.max(128)
                } else {
                    wanted
                };
                let n = read(&mut buffer[..request])?;
                if n == 0 {
                    break;
                }
                let ignored = opt.skip.min(n as u64) as usize;
                opt.skip -= ignored as u64;
                for &b in &buffer[ignored..n] {
                    if opt.limit == 0 {
                        break;
                    }
                    opt.limit -= 1;
                    if let Some(min) = opt.strings {
                        if printable(b) {
                            if string.is_empty() {
                                start = pos
                            }
                            string.push(b)
                        } else {
                            if b == 0 && string.len() >= min {
                                let addr = engine::address_label(
                                    if string.is_empty() { pos } else { start },
                                    &opt.c,
                                );
                                text.push_str(&addr);
                                if !addr.is_empty() {
                                    text.push(' ')
                                }
                                text.push_str(core::str::from_utf8(&string).unwrap());
                                text.push('\n')
                            }
                            string.clear()
                        }
                        pos += 1;
                    } else {
                        pending.push(b);
                        if pending.len() == opt.c.width {
                            if !opt.c.duplicates && pending == previous {
                                if !repeated {
                                    text.push_str("*\n")
                                }
                                repeated = true
                            } else {
                                engine::row(&opt.c, &pending, pos, &mut text);
                                repeated = false
                            }
                            pos += pending.len() as u64;
                            previous.clear();
                            previous.extend_from_slice(&pending);
                            pending.clear();
                        }
                    }
                }
                launch.write_stdout(&engine::output_bytes(&text))?;
                text.clear();
            }
            Ok(())
        });
        if let Err(e) = result {
            launch.write_stderr(
                format!(
                    "od: {}: {}\n",
                    file.to_string_lossy(),
                    nova_cli::console::reason(e)
                )
                .as_bytes(),
            )?;
            failed = true;
        }
        if opt.limit == 0 {
            break;
        }
    }
    if opt.skip > 0 {
        launch.write_stderr(b"od: cannot skip past end of combined input\n")?;
        return Err(1);
    }
    if let Some(min) = opt.strings {
        if opt.limit == 0 && !string.is_empty() && string.len() >= min {
            let addr = engine::address_label(start, &opt.c);
            text.push_str(&addr);
            if !addr.is_empty() {
                text.push(' ')
            }
            text.push_str(core::str::from_utf8(&string).unwrap());
            text.push('\n')
        }
    }
    if !pending.is_empty() {
        engine::row(&opt.c, &pending, pos, &mut text);
        pos += pending.len() as u64;
    }
    if opt.strings.is_none() && (opt.c.radix != b'n' || opt.c.label.is_some()) {
        text.push_str(&engine::address_label(pos, &opt.c));
        text.push('\n')
    }
    launch.write_stdout(&engine::output_bytes(&text))?;
    if failed { Err(1) } else { Ok(()) }
}
#[unsafe(no_mangle)]
extern "C" fn run() -> ! {
    let result = Launch::current().and_then(|launch| execute(&launch));
    rt::exit(if result.is_ok() { 0 } else { 1 })
}
