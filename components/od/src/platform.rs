//! Classification des octets par la locale Darwin.
pub fn printable(b: u8) -> bool {
    unsafe extern "C" {
        fn isprint(c: i32) -> i32;
    }
    unsafe { isprint(b as i32) != 0 }
}

/// Le moteur calcule les chiffres ; seule la ponctuation dépend de Darwin.
pub fn float_value(bits: u64, f: &crate::engine::Format) -> String {
    let text = crate::float::float_value(bits, f);
    unsafe extern "C" {
        fn localeconv() -> *const *const core::ffi::c_char;
    }
    let ptr = unsafe { localeconv() };
    if ptr.is_null() {
        return text;
    }
    let point = unsafe { std::ffi::CStr::from_ptr(*ptr) }.to_string_lossy();
    if point == "." {
        text
    } else {
        text.replace('.', &point)
    }
}

/// Interroge la locale déjà sélectionnée, sans la modifier.
pub fn utf8_locale() -> bool {
    unsafe extern "C" {
        fn setlocale(category: i32, value: *const core::ffi::c_char) -> *const core::ffi::c_char;
    }
    let value = unsafe { setlocale(2, core::ptr::null()) };
    !value.is_null()
        && unsafe { std::ffi::CStr::from_ptr(value) }
            .to_bytes()
            .windows(5)
            .any(|s| s.eq_ignore_ascii_case(b"UTF-8"))
}

pub fn quote_argument(s: &str) -> String {
    if utf8_locale() {
        crate::args::quote_unicode(s, printable_character)
    } else {
        crate::args::quote_number(s)
    }
}

pub fn printable_character(c: char) -> bool {
    unsafe extern "C" {
        fn iswprint(value: u32) -> i32;
    }
    unsafe { iswprint(c as u32) != 0 }
}
