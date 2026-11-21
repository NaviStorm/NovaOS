use crate::{
    engine::{Config, formats},
    float,
};
use alloc::{
    borrow::Cow,
    format,
    string::{String, ToString},
    vec,
    vec::Vec,
};
#[derive(Clone)]
pub struct Arg(pub Vec<u8>);
impl Arg {
    pub fn to_string_lossy(&self) -> Cow<'_, str> {
        String::from_utf8_lossy(&self.0)
    }
}
impl From<&str> for Arg {
    fn from(s: &str) -> Self {
        Self(s.as_bytes().to_vec())
    }
}
impl PartialEq<&str> for Arg {
    fn eq(&self, s: &&str) -> bool {
        self.0 == s.as_bytes()
    }
}
pub enum Action {
    Help(Vec<String>),
    Version(Vec<String>),
    Run(Options),
}
pub struct Options {
    pub c: Config,
    pub files: Vec<Arg>,
    pub skip: u64,
    pub limit: u64,
    pub strings: Option<usize>,
    pub warnings: Vec<String>,
}
pub fn parse(raw: Vec<Arg>, printable: fn(u8) -> bool) -> Result<Action, String> {
    parse_with(raw, printable, false)
}
pub fn parse_with(raw: Vec<Arg>, printable: fn(u8) -> bool, posix: bool) -> Result<Action, String> {
    let mut warnings = Vec::new();
    let mut format_errors = Vec::new();
    let mut c = Config {
        formats: vec![],
        width: 16,
        radix: b'o',
        big: false,
        duplicates: false,
        label: None,
        float: float::float_value,
        printable: printable,
    };
    let mut files = Vec::<Arg>::new();
    let mut args = raw.into_iter();
    let mut end = false;
    let mut skip = 0u64;
    let mut limit = u64::MAX;
    let mut strings = None;
    let mut traditional = false;
    let mut modern = false;
    while let Some(a) = args.next() {
        let original = a.to_string_lossy();
        let long_name = original
            .strip_prefix("--")
            .map(|x| x.split('=').next().unwrap().to_string());
        let explicit_empty = original.starts_with("--") && original.ends_with('=');
        let translated = if end {
            original.into_owned()
        } else {
            long_option(&original)?
        };
        let s = translated.as_str();
        if end || !s.starts_with('-') || s == "-" {
            if posix {
                end = true;
            }
            files.push(a);
            continue;
        }
        if s == "--" {
            end = true;
            continue;
        }
        if s == "--version" {
            return Ok(Action::Version(format_errors));
        }
        if s == "--help" {
            return Ok(Action::Help(format_errors));
        }
        if s == "--traditional" {
            traditional = true;
            continue;
        }
        let mut chars = s[1..].char_indices().peekable();
        while let Some((idx, k)) = chars.next() {
            let tail = &s[idx + 2..];
            match k {
                'v' => {
                    c.duplicates = true;
                    modern = true;
                }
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
                    let val = if explicit_empty {
                        String::new()
                    } else if !tail.is_empty() {
                        tail.to_string()
                    } else if k == 'w' {
                        "32".into()
                    } else {
                        args.next()
                            .ok_or_else(|| {
                                long_name.as_ref().map_or_else(
                                    || format!("option requires an argument -- '{k}'"),
                                    |name| format!("option '--{name}' requires an argument"),
                                )
                            })?
                            .to_string_lossy()
                            .into_owned()
                    };
                    match k {
                        'A' => {
                            if val.is_empty() || !b"doxn".contains(&val.as_bytes()[0]) {
                                return Err(format!(
                                    "invalid output address radix '{}'; it must be one character from [doxn]",
                                    val.chars().next().unwrap_or('\0')
                                ));
                            }
                            c.radix = val.as_bytes()[0]
                        }
                        'j' => skip = number(&val, k, long_name.as_deref())?,
                        'N' => limit = number(&val, k, long_name.as_deref())?,
                        'S' => {
                            let n = number(&val, k, long_name.as_deref())?;
                            strings = Some(n as usize)
                        }
                        't' => match formats(&val) {
                            Ok(f) => c.formats.extend(f),
                            Err(e) => format_errors.push(e),
                        },
                        _ => {
                            c.width = number(&val, k, long_name.as_deref())? as usize;
                        }
                    }
                    break;
                }
                '-' => {
                    let endian = if s == "--endian=" && !explicit_empty {
                        args.next()
                            .ok_or_else(|| "option '--endian' requires an argument".to_string())?
                            .to_string_lossy()
                            .into_owned()
                    } else {
                        s.trim_start_matches("--endian=").to_string()
                    };
                    if !endian.is_empty() && "big".starts_with(&endian) {
                        c.big = true
                    } else if !endian.is_empty() && "little".starts_with(&endian) {
                        c.big = false
                    } else {
                        return Err(format!(
                            "{} argument '{endian}' for '--endian'\nValid arguments are:\n  - 'little'\n  - 'big'",
                            if endian.is_empty() {
                                "ambiguous"
                            } else {
                                "invalid"
                            }
                        ));
                    }
                    break;
                }
                _ => return Err(format!("invalid option -- '{k}'")),
            }
        }
    }
    if !format_errors.is_empty() {
        return Err(format_errors.join("\nod: "));
    }
    if traditional || !modern {
        match files.len() {
            1 if traditional || files[0].0.starts_with(b"+") => {
                if let Some(offset) = old_offset(&files[0].to_string_lossy())? {
                    skip = offset;
                    files.clear();
                }
            }
            2 if traditional
                || files[1]
                    .0
                    .first()
                    .is_some_and(|b| *b == b'+' || b.is_ascii_digit()) =>
            {
                if let Some(second) = old_offset(&files[1].to_string_lossy())? {
                    let first = if traditional {
                        old_offset(&files[0].to_string_lossy())?
                    } else {
                        None
                    };
                    if let Some(first) = first {
                        skip = first;
                        c.label = Some((first, second));
                        files.clear();
                    } else {
                        skip = second;
                        files.pop();
                    }
                }
            }
            3 if traditional => {
                if let Some(offset) = old_offset(&files[1].to_string_lossy())? {
                    if let Some(label) = old_offset(&files[2].to_string_lossy())? {
                        skip = offset;
                        c.label = Some((offset, label));
                        files.truncate(1);
                    }
                }
            }
            _ => {}
        }
        if traditional && files.len() > 1 {
            return Err(format!(
                "extra operand {}\nod: compatibility mode supports at most one file",
                quote_number(&files[1].to_string_lossy())
            ));
        }
    }
    if limit != u64::MAX && skip.checked_add(limit).is_none_or(|n| n > i64::MAX as u64) {
        return Err("skip-bytes + read-bytes is too large".into());
    }
    if strings.is_some() && !c.formats.is_empty() {
        return Err("no type may be specified when dumping strings".into());
    }
    if c.formats.is_empty() {
        c.formats = formats("o2")?
    }
    let align = c.formats.iter().map(|f| f.size).max().unwrap();
    if c.width == 0 || c.width % align != 0 {
        warnings.push(format!(
            "warning: invalid width {}; using {align} instead",
            c.width
        ));
        c.width = align
    }
    if files.is_empty() {
        files.push("-".into())
    }
    Ok(Action::Run(Options {
        c,
        files,
        skip,
        limit,
        strings,
        warnings,
    }))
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
        if matches.len() > 1 {
            let names = matches
                .iter()
                .map(|(name, _)| format!(" '--{name}'"))
                .collect::<String>();
            return Err(format!("option '{s}' is ambiguous; possibilities:{names}"));
        }
        return Err(format!("unrecognized option '{s}'"));
    };
    if ["v", "-help", "-version", "-traditional"].contains(short) && val.is_some() {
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

fn number(s: &str, option: char, long: Option<&str>) -> Result<u64, String> {
    let name = if long.is_some() {
        match option {
            'j' => "--skip-bytes",
            'N' => "--read-bytes",
            'w' => "--width",
            _ => "--strings",
        }
        .to_string()
    } else {
        format!("-{option}")
    };
    let quoted = quote_number(s);
    let invalid = || format!("invalid {name} argument {quoted}");
    let suffix_error = || format!("invalid suffix in {name} argument {quoted}");
    let overflow = || format!("{name} argument {quoted} too large");
    let raw = s.trim_start_matches(|c: char| c.is_ascii_whitespace());
    let negative = raw.starts_with('-');
    let raw = raw
        .strip_prefix('+')
        .or_else(|| raw.strip_prefix('-'))
        .unwrap_or(raw);
    let (radix, raw) = if option == 'w' {
        (10, raw)
    } else if (raw.starts_with("0x") || raw.starts_with("0X"))
        && raw.as_bytes().get(2).is_some_and(u8::is_ascii_hexdigit)
    {
        (16, &raw[2..])
    } else if raw.starts_with('0') && raw.len() > 1 {
        (8, raw)
    } else {
        (10, raw)
    };
    let end = raw.find(|c: char| !c.is_digit(radix)).unwrap_or(raw.len());
    let n = if end == 0 {
        if option != 'w'
            && raw
                .as_bytes()
                .first()
                .is_some_and(|c| b"bEGKkMmPQRTYZ".contains(c))
        {
            Some(1)
        } else {
            return Err(invalid());
        }
    } else {
        u64::from_str_radix(&raw[..end], radix).ok()
    };
    if negative && n != Some(0) {
        return Err(invalid());
    }
    let suffix = &raw[end..];
    let factor = if suffix.is_empty() {
        Some(1)
    } else if option == 'w' {
        return Err(suffix_error());
    } else if suffix == "b" {
        Some(512)
    } else {
        let first = suffix.as_bytes()[0];
        if !b"EGKkMmPQRTYZ".contains(&first) {
            return Err(suffix_error());
        }
        let power = b"KMGTPEZYRQ"
            .iter()
            .position(|&x| x == first.to_ascii_uppercase())
            .unwrap()
            + 1;
        let base: u64 = if suffix.len() == 1 || (suffix.len() == 3 && suffix.ends_with("iB")) {
            1024
        } else if suffix.len() == 2 && suffix.ends_with('B') {
            1000
        } else {
            return Err(suffix_error());
        };
        base.checked_pow(power as u32)
    };
    let value = if n == Some(0) {
        0
    } else {
        n.and_then(|n| factor.and_then(|f| n.checked_mul(f)))
            .ok_or_else(overflow)?
    };
    if value > i64::MAX as u64 || (option == 'S' && value == i64::MAX as u64) {
        return Err(overflow());
    }
    if option == 'w' && value == 0 {
        return Err(invalid());
    }
    Ok(value)
}

fn old_offset(original: &str) -> Result<Option<u64>, String> {
    let s = original.strip_prefix('+').unwrap_or(original);
    if !s.as_bytes().first().is_some_and(u8::is_ascii_digit) {
        return Ok(None);
    }
    let (s, m) = s
        .strip_suffix('b')
        .or_else(|| s.strip_suffix('B'))
        .map_or((s, 1), |s| (s, 512));
    let (s, radix) = if let Some(s) = s.strip_suffix('.') {
        (s, 10)
    } else if let Some(s) = s.strip_prefix("0x").or_else(|| s.strip_prefix("0X")) {
        (s, 16)
    } else {
        (s, 8)
    };
    if s.is_empty() || !s.chars().all(|c| c.is_digit(radix)) {
        return Ok(None);
    }
    u64::from_str_radix(s, radix)
        .ok()
        .and_then(|n| n.checked_mul(m))
        .filter(|n| *n <= i64::MAX as u64)
        .map(Some)
        .ok_or_else(|| format!("{original}: Result too large"))
}

fn quote_number(s: &str) -> String {
    let mut out = String::from("'");
    for byte in s.bytes() {
        match byte {
            b'\t' => out.push_str("\\t"),
            b'\n' => out.push_str("\\n"),
            b'\r' => out.push_str("\\r"),
            7 => out.push_str("\\a"),
            8 => out.push_str("\\b"),
            11 => out.push_str("\\v"),
            12 => out.push_str("\\f"),
            b'\\' => out.push_str("\\\\"),
            b'\'' => out.push_str("\\'"),
            32..=126 => out.push(byte as char),
            _ => out.push_str(&format!("\\{byte:03o}")),
        }
    }
    out.push('\'');
    out
}
