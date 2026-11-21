use crate::{args, docs, documentation, engine, platform};
use engine::row;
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
                eprintln!("od: {message}");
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
            io::stdout()
                .write_all(text.as_bytes())
                .map_err(|e| e.to_string())?;
            return Ok(());
        }
    };
    c.float = platform::float_value;
    for w in warnings {
        eprintln!("od: {w}");
    }
    let mut stringbuf = Vec::new();
    let mut stringstart = 0;
    let mut out = io::BufWriter::with_capacity(262144, io::stdout().lock());
    let mut pending = Vec::new();
    if strings.is_none() {
        pending
            .try_reserve_exact(c.width)
            .map_err(|_| "memory exhausted")?;
    }
    let mut previous = Vec::new();
    let mut repeated = false;
    let mut pos = skip;
    let mut text = String::new();
    let mut failed = false;
    let mut opened = false;
    for file in files {
        let mut input: Box<dyn Read> = if file == "-" {
            {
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
                    if skip > 0 {
                        if let Ok(meta) = f.metadata() {
                            use std::os::unix::fs::MetadataExt;
                            if meta.is_file() && meta.len() > meta.blksize() {
                                if skip > meta.len() {
                                    skip -= meta.len();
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
                    Box::new(f)
                }
                Err(e) => {
                    let msg = e.to_string();
                    let reason = msg.split(" (os error ").next().unwrap_or(&msg);
                    eprintln!("od: {}: {reason}", quoted_file(&file.0));
                    failed = true;
                    continue;
                }
            }
        };
        opened = true;
        let mut buf = [0u8; 65536];
        loop {
            let wanted = skip.saturating_add(limit).min(buf.len() as u64) as usize;
            let count = match input.read(&mut buf[..wanted]) {
                Err(e) if e.kind() == io::ErrorKind::Interrupted => continue,
                Ok(n) => n,
                Err(e) => {
                    let msg = e.to_string();
                    let reason = msg.split(" (os error ").next().unwrap_or(&msg);
                    eprintln!("od: {}: {reason}", quoted_file(&file.0));
                    failed = true;
                    break;
                }
            };
            if count == 0 {
                break;
            }
            let start = (skip.min(count as u64)) as usize;
            skip -= start as u64;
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
                            let addr = engine::address_label(
                                if stringbuf.is_empty() {
                                    pos
                                } else {
                                    stringstart
                                },
                                &c,
                            );
                            text.push_str(&addr);
                            if !addr.is_empty() {
                                text.push(' ')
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
                        row(&c, &pending, pos, &mut text);
                        repeated = false
                    }
                    pos += pending.len() as u64;
                    previous.clear();
                    previous.extend_from_slice(&pending);
                    pending.clear();
                    if text.len() > 65536 {
                        out.write_all(&engine::output_bytes(&text))
                            .map_err(|e| e.to_string())?;
                        text.clear()
                    }
                }
            }
            if strings.is_some() && text.len() > 65536 {
                out.write_all(&engine::output_bytes(&text))
                    .map_err(|e| e.to_string())?;
                text.clear();
            }
            if limit == 0 {
                break;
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
            let addr = engine::address_label(stringstart, &c);
            text.push_str(&addr);
            if !addr.is_empty() {
                text.push(' ')
            }
            text.extend(stringbuf.iter().map(|&b| b as char));
            text.push('\n')
        }
    }
    if !pending.is_empty() {
        row(&c, &pending, pos, &mut text);
        pos += pending.len() as u64
    }
    if (!failed || pos > 0) && strings.is_none() && (c.radix != b'n' || c.label.is_some()) {
        text.push_str(&engine::address_label(pos, &c));
        text.push('\n')
    }
    out.write_all(&engine::output_bytes(&text))
        .and_then(|_| out.flush())
        .map_err(|e| e.to_string())?;
    if failed { Err(String::new()) } else { Ok(()) }
}
pub fn main() {
    unsafe extern "C" {
        fn setlocale(category: i32, value: *const std::ffi::c_char) -> *const std::ffi::c_char;
        fn signal(sig: i32, handler: usize) -> usize;
    }
    unsafe {
        setlocale(0, c"".as_ptr());
        signal(13, 0);
    }
    if let Err(e) = run() {
        if !e.is_empty() {
            eprintln!("od: {e}");
        }
        if e.starts_with("option ")
            || e.starts_with("unrecognized option")
            || e.starts_with("invalid option")
            || e.starts_with("extra operand")
            || e.contains("for '--endian'")
        {
            eprintln!("Try 'od --help' for more information.");
        }
        std::process::exit(1)
    }
}

struct StandardInput(std::mem::ManuallyDrop<File>);
impl Read for StandardInput {
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
        self.0.read(buf)
    }
}

fn quoted_file(bytes: &[u8]) -> String {
    let s = String::from_utf8_lossy(bytes);
    if !s.is_empty()
        && s.bytes()
            .all(|b| b.is_ascii_alphanumeric() || b"_+-.,/@%".contains(&b))
    {
        return s.into_owned();
    }
    if !s.contains('\'') {
        return format!("'{s}'");
    }
    if !s.contains(['$', '`', '"', '\\']) {
        return format!("\"{s}\"");
    }
    format!("'{}'", s.replace('\'', "'\\''"))
}
