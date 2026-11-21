//! Adaptateur Darwin : conversions décimales et classification de la locale.
use crate::engine::Format;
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
            let v = (frac as f64) * 2f64.powi(-24);
            if sign != 0 { -v } else { v }
        } else {
            f32::from_bits(sign | (((exp as u32) + 112) << 23) | ((frac as u32) << 13)) as f64
        }
    };
    unsafe extern "C" {
        fn snprintf(dst: *mut u8, n: usize, fmt: *const u8, ...) -> i32;
    }
    let mut buf = [0u8; 128];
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
        let n = unsafe {
            snprintf(
                buf.as_mut_ptr(),
                buf.len(),
                c"%.*g".as_ptr().cast(),
                precision,
                x,
            )
        };
        let s = std::str::from_utf8(&buf[..n.max(0) as usize]).unwrap();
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
            return s.to_owned();
        }
    }
    unreachable!()
}

pub fn printable(b: u8) -> bool {
    unsafe extern "C" {
        fn isprint(c: i32) -> i32;
    }
    unsafe { isprint(b as i32) != 0 }
}
