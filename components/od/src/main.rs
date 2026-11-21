extern crate alloc;
mod docs;
#[allow(dead_code)]
#[path = "../../libraries/documentation.rs"]
mod documentation;
mod engine;
mod platform;
use engine::{Config, address, formats, row};
use std::{
    env,
    ffi::OsString,
    fs::File,
    io::{self, Read, Write},
};
fn run() -> Result<(), String> {
    let mut c = Config {
        formats: vec![],
        width: 16,
        radix: b'o',
        big: false,
        duplicates: false,
        label: None,
        float: platform::float_value,
        printable: platform::printable,
    };
    let mut files = Vec::<OsString>::new();
    let mut args = env::args_os().skip(1);
    let mut end = false;
    let mut skip = 0u64;
    let mut limit = u64::MAX;
    let mut strings = None;
    let mut stringbuf = Vec::new();
    let mut stringstart = 0;
    let mut traditional = false;
    let mut modern = false;
    while let Some(a) = args.next() {
        let original = a.to_string_lossy();
        let translated = long_option(&original)?;
        let s = translated.as_str();
        if end || !s.starts_with('-') || s == "-" {
            files.push(a);
            continue;
        }
        if s == "--" {
            end = true;
            continue;
        }
        if s == "--version" {
            io::stdout()
                .write_all(b"od (NovaOS) 0.24.0\nMIT License. Written by NovaOS contributors.\n")
                .map_err(|e| format!("write error: {e}"))?;
            return Ok(());
        }
        if s == "--help" {
            let lang = documentation::Language::from_tag(env::var("LANG").ok().as_deref());
            io::stdout()
                .write_all(docs::help(matches!(lang, documentation::Language::French)).as_bytes())
                .map_err(|e| format!("write error: {e}"))?;
            return Ok(());
        }
        if s == "--traditional" {
            traditional = true;
            continue;
        }
        let mut chars = s[1..].char_indices().peekable();
        while let Some((idx, k)) = chars.next() {
            let tail = &s[idx + 2..];
            match k {
                'v' => c.duplicates = true,
                'a' | 'b' | 'c' | 'd' | 'i' | 'l' | 'o' | 's' | 'x' | 'f' | 'e' | 'F' | 'D'
                | 'H' | 'X' | 'I' | 'L' | 'O' | 'B' | 'h' => {
                    let t = match k {
                        'f' => "fF",
                        'e' | 'F' => "fD",
                        'D' => "u4",
                        'H' | 'X' => "x4",
                        'I' | 'L' => "dL",
                        'O' => "o4",
                        'B' => "o2",
                        'a' => "a",
                        'b' => "o1",
                        'c' => "c",
                        'd' => "u2",
                        'i' => "dI",
                        'l' => "dL",
                        'o' => "o2",
                        's' => "d2",
                        _ => "x2",
                    };
                    c.formats.extend(formats(t)?)
                }
                'A' | 'j' | 'N' | 't' | 'w' | 'S' => {
                    modern = true;
                    let val = if !tail.is_empty() {
                        tail.to_string()
                    } else if k == 'w' {
                        "32".into()
                    } else {
                        args.next()
                            .ok_or_else(|| format!("option requires an argument -- '{k}'"))?
                            .to_string_lossy()
                            .into_owned()
                    };
                    match k {
                        'A' => {
                            if val.len() != 1 || !b"doxn".contains(&val.as_bytes()[0]) {
                                return Err(format!(
                                    "invalid output address radix '{val}'; it must be one character from [doxn]"
                                ));
                            }
                            c.radix = val.as_bytes()[0]
                        }
                        'j' => skip = number(&val)?,
                        'N' => limit = number(&val)?,
                        'S' => {
                            let n = number(&val)?;
                            strings = Some(n as usize)
                        }
                        't' => c.formats.extend(formats(&val)?),
                        _ => {
                            c.width = val
                                .parse()
                                .map_err(|_| format!("invalid -w argument '{val}'"))?;
                            if c.width == 0 {
                                return Err(format!("invalid -w argument '{val}'"));
                            }
                        }
                    }
                    break;
                }
                '-' => {
                    if s == "--endian=big" {
                        c.big = true
                    } else if s == "--endian=little" {
                        c.big = false
                    } else {
                        return Err(format!("unrecognized option '{s}'"));
                    }
                    break;
                }
                _ => return Err(format!("invalid option -- '{k}'")),
            }
        }
    }
    if traditional || !modern {
        let vals: Vec<_> = files
            .iter()
            .map(|x| old_offset(&x.to_string_lossy()))
            .collect();
        let n = files.len();
        if traditional && n >= 2 && n <= 3 && vals[n - 1].is_some() && vals[n - 2].is_some() {
            skip = vals[n - 2].unwrap();
            c.label = Some((skip, vals[n - 1].unwrap()));
            files.truncate(n - 2)
        } else if n >= 1
            && n <= 2
            && vals[n - 1].is_some()
            && (traditional || n == 2 || files[n - 1].to_string_lossy().starts_with('+'))
        {
            skip = vals[n - 1].unwrap();
            files.pop();
        }
        if traditional && files.len() > 1 {
            return Err("compatibility mode supports at most one file".into());
        }
    }
    if strings.is_some() && !c.formats.is_empty() {
        return Err("no type may be specified when dumping strings".into());
    }
    if c.formats.is_empty() {
        c.formats = formats("o2")?
    }
    let align = c.formats.iter().map(|f| f.size).max().unwrap();
    if c.width == 0 || c.width % align != 0 {
        eprintln!(
            "od: warning: invalid width {}; using {align} instead",
            c.width
        );
        c.width = align
    }
    if files.is_empty() {
        files.push("-".into())
    }
    let mut out = io::BufWriter::with_capacity(262144, io::stdout().lock());
    let mut pending = Vec::new();
    pending
        .try_reserve_exact(c.width)
        .map_err(|_| "memory exhausted")?;
    let mut previous = Vec::new();
    let mut repeated = false;
    let mut pos = skip;
    let mut text = String::new();
    let mut failed = false;
    for file in files {
        let mut input: Box<dyn Read> = if file == "-" {
            Box::new(io::stdin())
        } else {
            match File::open(&file) {
                Ok(f) => Box::new(f),
                Err(e) => {
                    let msg = e.to_string();
                    let reason = msg.split(" (os error ").next().unwrap_or(&msg);
                    eprintln!("od: {}: {reason}", file.to_string_lossy());
                    failed = true;
                    continue;
                }
            }
        };
        let mut buf = [0u8; 65536];
        loop {
            let wanted = skip.saturating_add(limit).min(buf.len() as u64) as usize;
            let count = match input.read(&mut buf[..wanted]) {
                Err(e) if e.kind() == io::ErrorKind::Interrupted => continue,
                r => r.map_err(|e| e.to_string())?,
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
                            let addr = address(
                                if stringbuf.is_empty() {
                                    pos
                                } else {
                                    stringstart
                                },
                                c.radix,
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
    if skip > 0 {
        return Err("cannot skip past end of combined input".into());
    }
    if !pending.is_empty() {
        row(&c, &pending, pos, &mut text);
        pos += pending.len() as u64
    }
    if strings.is_none() && (c.radix != b'n' || c.label.is_some()) {
        text.push_str(&engine::address_label(pos, &c));
        text.push('\n')
    }
    out.write_all(&engine::output_bytes(&text))
        .and_then(|_| out.flush())
        .map_err(|e| e.to_string())?;
    if failed { Err(String::new()) } else { Ok(()) }
}
fn main() {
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
        if e.starts_with("option requires")
            || e.starts_with("unrecognized option")
            || e.starts_with("invalid option")
        {
            eprintln!("Try 'od --help' for more information.");
        }
        std::process::exit(1)
    }
}

fn long_option(s: &str) -> Result<String, String> {
    if !s.starts_with("--") || s == "--" {
        return Ok(s.into());
    }
    let (key, val) = s[2..]
        .split_once('=')
        .map_or((&s[2..], None), |(a, b)| (a, Some(b)));
    let table = [
        ("address-radix", "A"),
        ("skip-bytes", "j"),
        ("read-bytes", "N"),
        ("format", "t"),
        ("strings", "S"),
        ("output-duplicates", "v"),
        ("width", "w"),
        ("endian", "-endian"),
        ("traditional", "-traditional"),
        ("help", "-help"),
        ("version", "-version"),
    ];
    let matches: Vec<_> = table
        .iter()
        .filter(|(name, _)| name.starts_with(key))
        .collect();
    let found = table.iter().find(|(name, _)| *name == key).or_else(|| {
        if matches.len() == 1 {
            Some(matches[0])
        } else {
            None
        }
    });
    let Some((_, short)) = found else {
        return Err(format!("unrecognized option '{s}'"));
    };
    if ["v", "-help", "-version"].contains(short) && val.is_some() {
        return Err(format!("option '--{key}' doesn't allow an argument"));
    }
    Ok(if *short == "-endian" {
        format!("--endian={}", val.unwrap_or(""))
    } else {
        format!(
            "-{short}{}",
            val.unwrap_or(if *short == "S" { "3" } else { "" })
        )
    })
}

fn number(s: &str) -> Result<u64, String> {
    let (radix, raw) = if s.starts_with("0x") || s.starts_with("0X") {
        (16, &s[2..])
    } else if s.starts_with('0') && (s.len() > 1) {
        (8, s)
    } else {
        (10, s)
    };
    let end = raw.find(|c: char| !c.is_digit(radix)).unwrap_or(raw.len());
    let n = u64::from_str_radix(&raw[..end], radix).map_err(|_| format!("invalid number '{s}'"))?;
    let suffix = &raw[end..];
    let factor = if suffix.is_empty() {
        1
    } else if suffix == "b" {
        512
    } else {
        let letter = suffix.as_bytes()[0].to_ascii_uppercase();
        let p = b"KMGTPEZYRQ"
            .iter()
            .position(|&x| x == letter)
            .ok_or_else(|| format!("invalid suffix '{s}'"))?
            + 1;
        let base: u64 = if suffix.len() == 1 || suffix.ends_with("iB") {
            1024
        } else if suffix.ends_with('B') {
            1000
        } else {
            return Err(format!("invalid suffix '{s}'"));
        };
        base.checked_pow(p as u32)
            .ok_or_else(|| format!("number too large '{s}'"))?
    };
    n.checked_mul(factor)
        .ok_or_else(|| format!("number too large '{s}'"))
}

fn old_offset(s: &str) -> Option<u64> {
    let s = s.strip_prefix('+').unwrap_or(s);
    let (s, m) = s.strip_suffix('b').map_or((s, 1), |v| (v, 512));
    let (s, r) = s.strip_suffix('.').map_or((s, 8), |v| (v, 10));
    let (s, r) = s.strip_prefix("0x").map_or((s, r), |v| (v, 16));
    u64::from_str_radix(s, r).ok()?.checked_mul(m)
}
