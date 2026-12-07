//! Conversion flottante autonome, utilisable sans libc.
use super::engine::Format;
use alloc::string::{String, ToString};
pub fn float_value(bits: u64, f: &Format) -> String {
    let x = if f.size == 8 {
        f64::from_bits(bits)
    } else if f.size == 4 {
        f32::from_bits(bits as u32) as f64
    } else if f.kind == b'B' {
        f32::from_bits((bits as u32) << 16) as f64
    } else {
        let h = bits as u16;
        let sign = ((h as u32) & 0x8000) << 16;
        let exp = (h >> 10) & 31;
        let frac = h & 1023;
        if exp == 31 {
            f32::from_bits(sign | 0x7f800000 | ((frac as u32) << 13)) as f64
        } else if exp == 0 {
            let v = (frac as f64) * (1.0 / 16777216.0);
            if sign != 0 { -v } else { v }
        } else {
            f32::from_bits(sign | (((exp as u32) + 112) << 23) | ((frac as u32) << 13)) as f64
        }
    };
    let subnormal = if f.size == 8 {
        x.abs() < f64::MIN_POSITIVE
    } else {
        x.abs() < (f32::MIN_POSITIVE as f64)
    };
    let min = if subnormal {
        1
    } else if f.size == 8 {
        15
    } else {
        6
    };
    let max = if f.size == 8 { 17 } else { 9 };
    for precision in min..=max {
        let text = general(x, precision as usize);
        let s = text.as_str();
        if x.is_nan()
            || precision == max
            || s.parse::<f64>().is_ok_and(|y| {
                if f.size == 8 {
                    y.to_bits() == x.to_bits()
                } else {
                    (y as f32).to_bits() == (x as f32).to_bits()
                }
            })
        {
            return s.to_string();
        }
    }
    unreachable!()
}

struct Text {
    bytes: [u8; 128],
    len: usize,
}
impl Text {
    fn new() -> Self {
        Self {
            bytes: [0; 128],
            len: 0,
        }
    }
    fn as_str(&self) -> &str {
        core::str::from_utf8(&self.bytes[..self.len]).unwrap()
    }
    fn push(&mut self, b: u8) {
        self.bytes[self.len] = b;
        self.len += 1;
    }
    fn append(&mut self, s: &[u8]) {
        self.bytes[self.len..self.len + s.len()].copy_from_slice(s);
        self.len += s.len();
    }
}
impl core::fmt::Write for Text {
    fn write_str(&mut self, s: &str) -> core::fmt::Result {
        if self.len + s.len() > self.bytes.len() {
            return Err(core::fmt::Error);
        }
        self.append(s.as_bytes());
        Ok(())
    }
}
fn general(x: f64, precision: usize) -> Text {
    use core::fmt::Write;
    let mut out = Text::new();
    if x.is_nan() {
        out.append(b"nan");
        return out;
    }
    if x.is_infinite() {
        out.append(if x.is_sign_negative() {
            b"-inf"
        } else {
            b"inf"
        });
        return out;
    }
    let mut scientific = Text::new();
    write!(&mut scientific, "{:.*e}", precision - 1, x).unwrap();
    let (mantissa, exponent) = scientific.as_str().split_once('e').unwrap();
    let exponent: i32 = exponent.parse().unwrap();
    let negative = mantissa.starts_with('-');
    let mut digits = [0u8; 24];
    let mut len = 0;
    for b in mantissa.bytes() {
        if b != b'.' && b != b'-' {
            digits[len] = b;
            len += 1;
        }
    }
    while len > 1 && digits[len - 1] == b'0' {
        len -= 1;
    }
    if negative {
        out.push(b'-')
    }
    if exponent < -4 || exponent >= precision as i32 {
        out.push(digits[0]);
        if len > 1 {
            out.push(b'.');
            out.append(&digits[1..len]);
        }
        write!(
            &mut out,
            "e{}{:>02}",
            if exponent < 0 { '-' } else { '+' },
            exponent.unsigned_abs()
        )
        .unwrap();
    } else {
        let point = exponent + 1;
        if point <= 0 {
            out.append(b"0.");
            for _ in 0..-point {
                out.push(b'0')
            }
            out.append(&digits[..len]);
        } else if point as usize >= len {
            out.append(&digits[..len]);
            for _ in len..point as usize {
                out.push(b'0')
            }
        } else {
            out.append(&digits[..point as usize]);
            out.push(b'.');
            out.append(&digits[point as usize..len]);
        }
    }
    out
}
