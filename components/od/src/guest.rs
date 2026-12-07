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
    let action = args::parse_with(raw, printable, launch.posix_options, args::quote_number)
        .map_err(|e| {
            let _ = launch.write_stderr(&args::diagnostic_bytes(&format!("od: {e}\n")));
            if args::usage_hint(&e) {
                let _ = launch.write_stderr(b"Try 'od --help' for more information.\n");
            }
            1u64
        })?;
    let mut opt = match action {
        Action::Help(diagnostics) => {
            for message in diagnostics {
                launch.write_stderr(&args::diagnostic_bytes(&format!("od: {message}\n")))?;
            }
            return launch.write_stdout(docs::help(launch.french).as_bytes());
        }
        Action::Version(diagnostics) => {
            for message in diagnostics {
                launch.write_stderr(&args::diagnostic_bytes(&format!("od: {message}\n")))?;
            }
            return launch.write_stdout(docs::version(launch.french).as_bytes());
        }
        Action::Run(o) => o,
    };
    let mut pending = Vec::new();
    let mut prepared = false;
    let mut opened = false;
    let mut previous = Vec::new();
    let mut repeated = false;
    let mut pos = opt.skip;
    let mut text = String::new();
    let mut string = Vec::new();
    let mut start = pos;
    let mut failed = false;
    let files = core::mem::take(&mut opt.files);
    for file in &files {
        let result = launch.with_input(&file.0, |read| {
            opened = true;
            if opt.skip == 0 {
                prepare(&opt, &mut prepared, &mut pending, &mut string, launch)?;
            }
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
                if opt.skip == 0 {
                    prepare(&opt, &mut prepared, &mut pending, &mut string, launch)?;
                }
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
                                let before = text.len();
                                let result = engine::append_address(
                                    if string.is_empty() { pos } else { start },
                                    &opt.c,
                                    &mut text,
                                );
                                finish_render(result, &text, launch)?;
                                if text.len() != before {
                                    text.push(' ');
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
                                let result = engine::row(&opt.c, &pending, pos, &mut text);
                                finish_render(result, &text, launch)?;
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
        if result == Err(u64::MAX) {
            return Err(1);
        }
        if let Err(e) = result {
            launch.write_stderr(
                format!("od: {}: {}\n", file.to_string_lossy(), input_error(e)).as_bytes(),
            )?;
            failed = true;
        }
        if opt.limit == 0 {
            break;
        }
    }
    if !opened && failed {
        return Err(1);
    }
    if opt.skip > 0 {
        launch.write_stderr(b"od: cannot skip past end of combined input\n")?;
        return Err(1);
    }
    if let Some(min) = opt.strings {
        if opt.limit == 0 && !string.is_empty() && string.len() >= min {
            let before = text.len();
            let result = engine::append_address(start, &opt.c, &mut text);
            finish_render(result, &text, launch)?;
            if text.len() != before {
                text.push(' ')
            }
            text.push_str(core::str::from_utf8(&string).unwrap());
            text.push('\n')
        }
    }
    if !pending.is_empty() {
        let result = engine::row(&opt.c, &pending, pos, &mut text);
        finish_render(result, &text, launch)?;
        pos += pending.len() as u64;
    }
    if (!failed || pos > 0)
        && opt.strings.is_none()
        && (opt.c.radix != b'n' || opt.c.label.is_some())
    {
        let result = engine::append_address(pos, &opt.c, &mut text);
        finish_render(result, &text, launch)?;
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

fn finish_render(result: Result<(), String>, text: &str, launch: &Launch) -> rt::Result<()> {
    if let Err(error) = result {
        launch.write_stdout(&engine::output_bytes(text))?;
        launch.write_stderr(format!("od: {error}\n").as_bytes())?;
        return Err(u64::MAX);
    }
    Ok(())
}

fn prepare(
    opt: &args::Options,
    prepared: &mut bool,
    pending: &mut Vec<u8>,
    string: &mut Vec<u8>,
    launch: &Launch,
) -> rt::Result<()> {
    if *prepared {
        return Ok(());
    }
    for warning in &opt.warnings {
        launch.write_stderr(format!("od: {warning}\n").as_bytes())?;
    }
    let result = engine::validate_layout(&opt.c).and_then(|_| {
        if let Some(minimum) = opt.strings {
            string
                .try_reserve_exact(minimum.checked_add(1).ok_or("memory exhausted")?)
                .map_err(|_| "memory exhausted".into())
        } else {
            pending
                .try_reserve_exact(opt.c.width)
                .map_err(|_| "memory exhausted".into())
        }
    });
    finish_render(result, "", launch)?;
    *prepared = true;
    Ok(())
}

fn input_error(error: u64) -> &'static str {
    use nova_cli::protocol as fs;
    match error {
        rt::DENIED => "Permission denied",
        rt::NO_MEMORY => "Cannot allocate memory",
        rt::BAD_ARGUMENT => "Invalid argument",
        fs::NOT_FOUND => "No such file or directory",
        fs::IS_DIR => "Is a directory",
        fs::NOT_DIR => "Not a directory",
        fs::IO => "Input/output error",
        _ => nova_cli::console::reason(error),
    }
}
