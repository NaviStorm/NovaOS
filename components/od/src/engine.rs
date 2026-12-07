//! Moteur indépendant : aucun accès au système, données et résultats en octets.
use alloc::{
    format,
    string::{String, ToString},
    vec::Vec,
};
use core::fmt::Write;
#[derive(Clone, Debug)]
pub struct Format {
    pub kind: u8,
    pub size: usize,
    pub trailer: bool,
}
impl Format {
    pub fn width(&self) -> usize {
        match self.kind {
            b'd' => [0, 4, 6, 0, 11, 0, 0, 0, 20][self.size],
            b'u' => [0, 3, 5, 0, 10, 0, 0, 0, 20][self.size],
            b'f' | b'B' => {
                if self.size == 8 {
                    24
                } else {
                    15
                }
            }
            b'o' => (self.size * 8 + 2) / 3,
            b'x' => self.size * 2,
            _ => 3,
        }
    }
}
pub fn formats(text: &str) -> Result<Vec<Format>, String> {
    formats_quoted(text, super::args::quote_number)
}
pub fn formats_quoted(text: &str, quote: fn(&str) -> String) -> Result<Vec<Format>, String> {
    let quoted = quote(text);
    let b: Vec<u8> = text.chars().map(|c| c as u8).collect();
    let mut i = 0;
    let mut out = Vec::new();
    while i < b.len() {
        let k = b[i];
        i += 1;
        if !b"acdouxf".contains(&k) {
            return Err(format!(
                "invalid character '{}' in type string {}",
                k as char, quoted
            ));
        }
        let mut n = if b"ac".contains(&k) {
            1
        } else if k == b'f' {
            8
        } else {
            4
        };
        if !b"ac".contains(&k) && i < b.len() {
            match b[i] {
                b'C' if k != b'f' => {
                    n = 1;
                    i += 1
                }
                b'S' if k != b'f' => {
                    n = 2;
                    i += 1
                }
                b'I' if k != b'f' => {
                    n = 4;
                    i += 1
                }
                b'L' => {
                    n = 8;
                    i += 1
                }
                b'D' if k == b'f' => {
                    n = 8;
                    i += 1
                }
                b'F' if k == b'f' => {
                    n = 4;
                    i += 1
                }
                b'H' | b'B' if k == b'f' => {
                    n = 2;
                    i += 1
                }
                b'0'..=b'9' => {
                    let start = i;
                    while i < b.len() && b[i].is_ascii_digit() {
                        i += 1
                    }
                    n = core::str::from_utf8(&b[start..i])
                        .unwrap()
                        .parse()
                        .map_err(|_| format!("invalid type string {quoted}"))?
                }
                _ => {}
            }
        }
        if n > i32::MAX as usize {
            return Err(format!("invalid type string {quoted}"));
        }
        if ![1, 2, 4, 8].contains(&n) || (k == b'f' && n == 1) {
            return Err(format!(
                "invalid type string {quoted};\nthis system doesn't provide a {n}-byte {} type",
                if k == b'f' {
                    "floating point"
                } else {
                    "integral"
                }
            ));
        }
        let z = i < b.len() && b[i] == b'z';
        if z {
            i += 1
        }
        out.push(Format {
            kind: if k == b'f' && b.get(i.saturating_sub(1 + usize::from(z))) == Some(&b'B') {
                b'B'
            } else {
                k
            },
            size: n,
            trailer: z,
        });
    }
    Ok(out)
}
pub struct Config {
    pub formats: Vec<Format>,
    pub width: usize,
    pub radix: u8,
    pub big: bool,
    pub duplicates: bool,
    pub label: Option<(u64, u64)>,
    pub float: fn(u64, &Format) -> String,
    pub printable: fn(u8) -> bool,
}
pub fn address(n: u64, radix: u8) -> String {
    match radix {
        b'o' => format!("{n:07o}"),
        b'x' => format!("{n:06x}"),
        b'd' => format!("{n:07}"),
        _ => String::new(),
    }
}
fn value(
    f: &Format,
    bytes: &[u8],
    big: bool,
    float: fn(u64, &Format) -> String,
    printable: fn(u8) -> bool,
) -> String {
    let mut b = [0u8; 8];
    b[..bytes.len()].copy_from_slice(bytes);
    let mut u = 0u64;
    if big {
        for &x in &b[..f.size] {
            u = (u << 8) | x as u64
        }
    } else {
        for &x in b[..f.size].iter().rev() {
            u = (u << 8) | x as u64
        }
    }
    match f.kind {
        b'f' | b'B' => float(u, f),
        b'x' => format!("{u:0width$x}", width = f.width()),
        b'o' => format!("{u:0width$o}", width = f.width()),
        b'u' => u.to_string(),
        b'd' => ((u as i64) << (64 - f.size * 8) >> (64 - f.size * 8)).to_string(),
        b'a' => {
            let x = b[0] & 127;
            let names = [
                "nul", "soh", "stx", "etx", "eot", "enq", "ack", "bel", "bs", "ht", "nl", "vt",
                "ff", "cr", "so", "si", "dle", "dc1", "dc2", "dc3", "dc4", "nak", "syn", "etb",
                "can", "em", "sub", "esc", "fs", "gs", "rs", "us", "sp",
            ];
            if x <= 32 {
                names[x as usize].into()
            } else if x == 127 {
                "del".into()
            } else {
                (x as char).to_string()
            }
        }
        _ => match b[0] {
            0 => "\\0".into(),
            7 => "\\a".into(),
            8 => "\\b".into(),
            9 => "\\t".into(),
            10 => "\\n".into(),
            11 => "\\v".into(),
            12 => "\\f".into(),
            13 => "\\r".into(),
            x if printable(x) => (x as char).to_string(),
            x => format!("{x:03o}"),
        },
    }
}
pub fn row(cfg: &Config, bytes: &[u8], offset: u64, out: &mut String) -> Result<(), String> {
    append_address(offset, cfg, out)?;
    let address_width = match cfg.radix {
        b'n' if cfg.label.is_none() => 0,
        b'x' => 6,
        _ => 7,
    };
    let total = cfg
        .formats
        .iter()
        .map(|f| (f.width() + 1) * (cfg.width / f.size))
        .max()
        .unwrap_or(0);
    for (idx, f) in cfg.formats.iter().enumerate() {
        if idx != 0 {
            out.extend(core::iter::repeat_n(' ', address_width))
        }
        let fields = cfg.width / f.size;
        let padding = total - f.width() * fields;
        for (i, chunk) in bytes.chunks(f.size).enumerate() {
            let spaces = (padding * (i + 1)).div_ceil(fields) - (padding * i).div_ceil(fields);
            let v = value(f, chunk, cfg.big, cfg.float, cfg.printable);
            out.extend(core::iter::repeat_n(' ', spaces));
            let _ = write!(out, "{v:>width$}", width = f.width());
        }
        if f.trailer {
            let used = bytes.len().div_ceil(f.size);
            let consumed = used * f.width() + (padding * used).div_ceil(fields);
            out.extend(core::iter::repeat_n(' ', total - consumed));
            out.push_str("  >");
            for &b in bytes {
                out.push(if (cfg.printable)(b) { b as char } else { '.' })
            }
            out.push('<')
        }
        out.push('\n');
    }
    Ok(())
}

pub fn append_address(offset: u64, cfg: &Config, out: &mut String) -> Result<(), String> {
    out.push_str(&address(offset, cfg.radix));
    if let Some((start, label)) = cfg.label {
        let pseudo = if cfg.radix == b'n' {
            offset
        } else {
            out.push(' ');
            let value = offset as i128 - start as i128 + label as i128;
            if !(0..=i64::MAX as i128).contains(&value) {
                return Err("pseudo address too large for input".into());
            }
            value as u64
        };
        out.push('(');
        out.push_str(&address(
            pseudo,
            if cfg.radix == b'n' { b'o' } else { cfg.radix },
        ));
        out.push(')');
    }
    Ok(())
}

pub fn output_bytes(s: &str) -> Vec<u8> {
    s.chars().map(|c| c as u8).collect()
}

pub fn validate_layout(cfg: &Config) -> Result<(), String> {
    for f in &cfg.formats {
        let fields = (cfg.width / f.size).saturating_sub(1) as u128;
        if fields * fields > i64::MAX as u128 {
            return Err(format!("{} is too large", cfg.width));
        }
    }
    Ok(())
}
