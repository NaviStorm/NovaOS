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
