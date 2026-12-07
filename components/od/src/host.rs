use crate::{args, docs, documentation, engine, platform};

use std::{
    env,
    fs::File,
    io::{self, Read, Seek, SeekFrom, Write},
};
fn run() -> Result<(), String> {
    use std::os::unix::ffi::{OsStrExt, OsStringExt};
    let action = args::parse_with(
        env::args_os()
            .skip(1)
            .map(|s| args::Arg(s.into_vec()))
            .collect(),
        platform::printable,
        env::var_os("POSIXLY_CORRECT").is_some(),
        platform::quote_argument,
    )?;
    let args::Options {
        mut c,
        files,
        mut skip,
        mut limit,
        strings,
        warnings,
    } = match action {
        args::Action::Run(o) => o,
        doc => {
            let diagnostics = match &doc {
                args::Action::Help(d) | args::Action::Version(d) => d,
                _ => unreachable!(),
            };
            for message in diagnostics {
                print_error(message);
            }
            let fr = matches!(
                documentation::Language::from_tag(env::var("LANG").ok().as_deref()),
                documentation::Language::French
            );
            let text = if matches!(doc, args::Action::Help(_)) {
                docs::help(fr)
            } else {
                docs::version(fr)
            };
            platform::StandardOutput
                .write_all(text.as_bytes())
                .map_err(write_error)?;
            return Ok(());
        }
    };
    c.float = platform::float_value;
    let mut warnings = Some(warnings);
    let mut stringbuf = Vec::new();
    let mut stringstart = 0;
    let unwritable = platform::output_unwritable();
    let flush_size = if unwritable { 1024 } else { 65536 };
    let mut out = io::BufWriter::with_capacity(if unwritable { 1024 } else { 262144 }, platform::StandardOutput);
    let mut pending = Vec::new();
    let mut prepared = false;
    let mut previous = Vec::new();
    let mut repeated = false;
    let mut pos = skip;
    let mut text = String::new();
    let mut failed = false;
    let mut opened = false;
    let mut stdin_used = false;
    for file in files {
        let mut input: Box<dyn Input> = if file == "-" {
            stdin_used = true;
            if !platform::descriptor_open(0) {
                Box::new(ClosedInput)
            } else {
                use std::os::fd::FromRawFd;
                let mut f = std::mem::ManuallyDrop::new(unsafe { File::from_raw_fd(0) });
                if skip > 0
                    && f.metadata().is_ok_and(|m| !m.is_file())
                    && f.seek(SeekFrom::Current(skip as i64)).is_ok()
                {
                    skip = 0;
                }
                Box::new(StandardInput(f))
            }
        } else {
            match File::open(std::ffi::OsStr::from_bytes(&file.0)) {
                Ok(mut f) => {
                    opened = true;
                    if skip > 0 {
                        if let Ok(meta) = f.metadata() {
                            use std::os::unix::fs::MetadataExt;
                            if meta.is_file() && meta.len() > meta.blksize() {
                                if skip > meta.len() {
                                    skip -= meta.len();
                                    if let Err(e) = RegularInput(Some(f)).finish() {
                                        let message = e.to_string();
                                        file_error(&file.0, message.split(" (os error ").next().unwrap_or(&message));
                                        failed = true;
                                    }
                                    continue;
                                }
                                if f.seek(SeekFrom::Current(skip as i64)).is_ok() {
                                    skip = 0;
                                }
                            } else if !meta.is_file()
                                && f.seek(SeekFrom::Current(skip as i64)).is_ok()
                            {
                                skip = 0;
                            }
                        }
                    }
                    Box::new(RegularInput(Some(f)))
                }
                Err(e) => {
                    let msg = e.to_string();
                    let reason = msg.split(" (os error ").next().unwrap_or(&msg);
                    file_error(&file.0, reason);
                    failed = true;
                    continue;
                }
            }
        };
        opened = true;
        if skip == 0 {
            emit_warnings(&mut warnings);
            prepare_buffers(&c, strings, &mut pending, &mut stringbuf, &mut prepared)?;
        }
        let mut input_failed = false;
        let mut buf = [0u8; 65536];
        loop {
            let wanted = skip.saturating_add(limit).min(buf.len() as u64) as usize;
            let count = match input.read(&mut buf[..wanted]) {
                Ok(n) => n,
                Err(e) => {
                    let msg = e.to_string();
                    let reason = msg.split(" (os error ").next().unwrap_or(&msg);
                    file_error(if file == "-" { b"standard input" } else { &file.0 }, reason);
                    failed = true;
                    input_failed = true;
                    break;
                }
            };
            if count == 0 {
                break;
            }
            let start = (skip.min(count as u64)) as usize;
            skip -= start as u64;
            if skip == 0 {
                emit_warnings(&mut warnings);
                prepare_buffers(&c, strings, &mut pending, &mut stringbuf, &mut prepared)?;
            }
            for &b in &buf[start..count] {
                if limit == 0 {
                    break;
                }
                if let Some(min) = strings {
                    limit -= 1;
                    if platform::printable(b) {
                        if stringbuf.is_empty() {
                            stringstart = pos
                        }
                        stringbuf.push(b)
                    } else {
                        if b == 0 && stringbuf.len() >= min {
                            let before = text.len();
                            let result = engine::append_address(
                                if stringbuf.is_empty() {
                                    pos
                                } else {
                                    stringstart
                                },
                                &c,
                                &mut text,
                            );
                            finish_render(result, &text, &mut out)?;
                            if text.len() != before {
                                text.push(' ');
                            }
                            text.push_str(
                                &stringbuf.iter().map(|&b| b as char).collect::<String>(),
                            );
                            text.push('\n')
                        }
                        stringbuf.clear()
                    }
                    pos += 1;
                    continue;
                }
                pending.push(b);
                limit -= 1;
                if pending.len() == c.width {
                    if !c.duplicates && previous == pending {
                        if !repeated {
                            text.push_str("*\n")
                        }
                        repeated = true
                    } else {
                        let result = engine::row(&c, &pending, pos, &mut text);
                        finish_render(result, &text, &mut out)?;
                        repeated = false
                    }
                    pos += pending.len() as u64;
                    previous.clear();
                    previous.extend_from_slice(&pending);
                    pending.clear();
                    if text.len() > flush_size {
                        out.write_all(&engine::output_bytes(&text))
                            .map_err(write_error)?;
                        text.clear()
                    }
                }
            }
            if strings.is_some() && text.len() > flush_size {
                out.write_all(&engine::output_bytes(&text))
                    .map_err(write_error)?;
                text.clear();
            }
            if limit == 0 {
                break;
            }
        }
        if let Err(e) = input.finish() {
            if !input_failed {
                let message = e.to_string();
                file_error(&file.0, message.split(" (os error ").next().unwrap_or(&message));
                failed = true;
            }
        }
        if limit == 0 {
            break;
        }
    }
    if !opened && failed {
        return Err(String::new());
    }
    if skip > 0 {
        return Err("cannot skip past end of combined input".into());
    }
    if let Some(min) = strings {
        if limit == 0 && !stringbuf.is_empty() && stringbuf.len() >= min {
            let before = text.len();
            let result = engine::append_address(stringstart, &c, &mut text);
            finish_render(result, &text, &mut out)?;
            if text.len() != before {
                text.push(' ')
            }
            text.extend(stringbuf.iter().map(|&b| b as char));
            text.push('\n')
        }
    }
    if !pending.is_empty() {
        let result = engine::row(&c, &pending, pos, &mut text);
        finish_render(result, &text, &mut out)?;
        pos += pending.len() as u64
    }
    if (!failed || pos > 0) && strings.is_none() && (c.radix != b'n' || c.label.is_some()) {
        let result = engine::append_address(pos, &c, &mut text);
        finish_render(result, &text, &mut out)?;
        text.push('\n')
    }
    if stdin_used && let Err(e) = platform::close_descriptor(0) {
        let message = e.to_string();
        print_error(&format!("standard input: {}", message.split(" (os error ").next().unwrap_or(&message)));
        failed = true;
    }
    out.write_all(&engine::output_bytes(&text))
        .and_then(|_| out.flush())
        .map_err(write_error)?;
    if failed { Err(String::new()) } else { Ok(()) }
}
pub fn main() {
    platform::restore_standard_descriptors();
    unsafe extern "C" {
        fn setlocale(category: i32, value: *const std::ffi::c_char) -> *const std::ffi::c_char;
    }
    unsafe {
        setlocale(0, c"".as_ptr());
    }
    platform::restore_sigpipe();
    let mut failed = false;
    if let Err(e) = run() {
        if !e.is_empty() {
            print_error(&e);
        }
        if args::usage_hint(&e) {
            eprintln!("Try 'od --help' for more information.");
        }
        failed = true;
    }
    // Les erreurs différées de fermeture doivent déterminer le statut final.
    if let Err(e) = platform::close_descriptor(1) {
        if e.raw_os_error() != Some(9) { print_error(&write_error(e)); failed = true; }
    }
    if let Err(e) = platform::close_descriptor(2) {
        if e.raw_os_error() != Some(9) { failed = true; }
    }
    if failed { std::process::exit(1); }
}

trait Input: Read {
    fn finish(&mut self) -> io::Result<()> { Ok(()) }
}
struct RegularInput(Option<File>);
impl Read for RegularInput {
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> { self.0.as_mut().unwrap().read(buf) }
}
impl Input for RegularInput {
    fn finish(&mut self) -> io::Result<()> {
        use std::os::fd::IntoRawFd;
        self.0.take().map_or(Ok(()), |file| platform::close_descriptor(file.into_raw_fd()))
    }
}
struct ClosedInput;
impl Input for ClosedInput {}
impl Read for ClosedInput {
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
        if buf.is_empty() { Ok(0) } else { Err(io::Error::from_raw_os_error(9)) }
    }
}

struct StandardInput(std::mem::ManuallyDrop<File>);
impl Input for StandardInput {}
impl Read for StandardInput {
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
        self.0.read(buf)
    }
}

fn file_error(bytes: &[u8], reason: &str) {
    let mut error = io::stderr().lock();
    let _ = error
        .write_all(b"od: ")
        .and_then(|_| error.write_all(&quoted_file(bytes)))
        .and_then(|_| error.write_all(format!(": {reason}\n").as_bytes()));
}
fn quoted_file(bytes: &[u8]) -> Vec<u8> {
    let mut units: Vec<(&[u8], bool)> = Vec::new();
    let mut index = 0;
    while index < bytes.len() {
        let tail = &bytes[index..];
        let (length, printable) = if platform::utf8_locale() && tail[0] >= 128 {
            let valid = match std::str::from_utf8(tail) {
                Ok(s) => s,
                Err(e) => std::str::from_utf8(&tail[..e.valid_up_to()]).unwrap(),
            };
            valid.chars().next().map_or((1, false), |c| {
                (c.len_utf8(), platform::printable_character(c))
            })
        } else {
            (1, platform::printable(tail[0]))
        };
        units.push((&bytes[index..index + length], printable));
        index += length;
    }
    let all_printable = units.iter().all(|(_, p)| *p);
    if !bytes.is_empty()
        && units.iter().all(|(b, p)| {
            *p && (b[0] >= 128 || b[0].is_ascii_alphanumeric() || b"_+-.,/@%".contains(&b[0]))
        })
    {
        return bytes.to_vec();
    }
    if all_printable && bytes.contains(&b'\'') && !bytes.iter().any(|b| b"$`\"\\".contains(b)) {
        let mut out = vec![b'"'];
        out.extend_from_slice(bytes);
        out.push(b'"');
        return out;
    }
    let mut out = vec![b'\''];
    let mut escaped = false;
    for (unit, printable) in units {
        if printable {
            if escaped {
                out.extend_from_slice(b"''");
                escaped = false;
            }
            for &b in unit {
                if b == b'\'' {
                    out.extend_from_slice(b"'\\''");
                } else {
                    out.push(b);
                }
            }
        } else {
            if !escaped {
                out.extend_from_slice(b"'$'");
                escaped = true;
            }
            for &b in unit {
                let named = match b {
                    7 => Some(b'a'),
                    8 => Some(b'b'),
                    9 => Some(b't'),
                    10 => Some(b'n'),
                    11 => Some(b'v'),
                    12 => Some(b'f'),
                    13 => Some(b'r'),
                    _ => None,
                };
                if let Some(n) = named {
                    out.extend_from_slice(&[b'\\', n]);
                } else {
                    out.extend_from_slice(format!("\\{b:03o}").as_bytes());
                }
            }
        }
    }
    out.push(b'\'');
    out
}

fn emit_warnings(warnings: &mut Option<Vec<String>>) {
    if let Some(messages) = warnings.take() {
        for message in messages {
            eprintln!("od: {message}");
        }
    }
}

fn print_error(error: &str) {
    let _ = io::stderr().write_all(&args::diagnostic_bytes(&format!("od: {error}\n")));
}

fn prepare_buffers(
    cfg: &engine::Config,
    strings: Option<usize>,
    pending: &mut Vec<u8>,
    stringbuf: &mut Vec<u8>,
    prepared: &mut bool,
) -> Result<(), String> {
    if !*prepared {
        engine::validate_layout(cfg)?;
        if let Some(minimum) = strings {
            stringbuf
                .try_reserve_exact(minimum.checked_add(1).ok_or("memory exhausted")?)
                .map_err(|_| "memory exhausted")?;
        } else {
            pending
                .try_reserve_exact(cfg.width)
                .map_err(|_| "memory exhausted")?;
        }
        *prepared = true;
    }
    Ok(())
}

fn finish_render(
    result: Result<(), String>,
    text: &str,
    out: &mut impl Write,
) -> Result<(), String> {
    if let Err(error) = result {
        out.write_all(&engine::output_bytes(text))
            .and_then(|_| out.flush())
            .map_err(write_error)?;
        return Err(error);
    }
    Ok(())
}

fn write_error(error: io::Error) -> String {
    let message = error.to_string();
    format!(
        "write error: {}",
        message.split(" (os error ").next().unwrap_or(&message)
    )
}
