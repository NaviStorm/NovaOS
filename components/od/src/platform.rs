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

// Le runtime Rust peut rouvrir 0/1/2 sur /dev/null avant main. Relever leur état
// depuis le constructeur Mach-O, puis restituer uniquement les fermetures héritées.
use std::sync::atomic::{AtomicU8, Ordering};
static CLOSED_AT_ENTRY: AtomicU8 = AtomicU8::new(0);
static PIPE_IGNORED_AT_ENTRY: AtomicU8 = AtomicU8::new(0);
#[repr(C)]
struct SignalAction { handler: usize, mask: u32, flags: i32 }
pub fn restore_sigpipe() {
    unsafe extern "C" { fn signal(sig: i32, handler: usize) -> usize; }
    unsafe { signal(13, PIPE_IGNORED_AT_ENTRY.load(Ordering::Relaxed) as usize); }
}
unsafe extern "C" fn capture_standard_descriptors() {
    unsafe extern "C" { fn fcntl(fd: i32, command: i32, ...) -> i32; }
    let mut mask = 0;
    for fd in 0..3 {
        if unsafe { fcntl(fd, 1) } == -1 { mask |= 1 << fd; }
    }
    CLOSED_AT_ENTRY.store(mask, Ordering::Relaxed);
    unsafe extern "C" { fn sigaction(sig: i32, new: *const SignalAction, old: *mut SignalAction) -> i32; }
    let mut previous = SignalAction { handler: 0, mask: 0, flags: 0 };
    if unsafe { sigaction(13, core::ptr::null(), &mut previous) } == 0 {
        PIPE_IGNORED_AT_ENTRY.store(u8::from(previous.handler == 1), Ordering::Relaxed);
    }
}
#[used]
#[unsafe(link_section = "__DATA,__mod_init_func")]
static CAPTURE_STANDARD_DESCRIPTORS: unsafe extern "C" fn() = capture_standard_descriptors;

pub fn restore_standard_descriptors() {
    unsafe extern "C" { fn close(fd: i32) -> i32; }
    let mask = CLOSED_AT_ENTRY.load(Ordering::Relaxed);
    for fd in 0..3 {
        if mask & (1 << fd) != 0 { unsafe { close(fd); } }
    }
}
pub fn descriptor_open(fd: i32) -> bool {
    unsafe extern "C" { fn fcntl(fd: i32, command: i32, ...) -> i32; }
    unsafe { fcntl(fd, 1) != -1 }
}
pub fn close_descriptor(fd: i32) -> std::io::Result<()> {
    unsafe extern "C" { fn close(fd: i32) -> i32; }
    if unsafe { close(fd) } == 0 { Ok(()) } else { Err(std::io::Error::last_os_error()) }
}
/// std::io::Stdout peut absorber EBADF ; l'adaptateur doit conserver l'erreur Darwin.
pub struct StandardOutput;
impl std::io::Write for StandardOutput {
    fn write(&mut self, bytes: &[u8]) -> std::io::Result<usize> {
        unsafe extern "C" { fn write(fd: i32, ptr: *const core::ffi::c_void, len: usize) -> isize; }
        let count = unsafe { write(1, bytes.as_ptr().cast(), bytes.len()) };
        if count < 0 {
            let error = std::io::Error::last_os_error();
            // Darwin stdio signale EINTR : empêcher write_all de le réessayer
            // silencieusement, tout en conservant le diagnostic du système.
            if error.kind() == std::io::ErrorKind::Interrupted {
                Err(std::io::Error::other(error))
            } else { Err(error) }
        } else { Ok(count as usize) }
    }
    fn flush(&mut self) -> std::io::Result<()> { Ok(()) }
}

/// Darwin utilise son tampon de secours BUFSIZ (1024) si stdout est invalide.
/// Conserver le moment de l'échec, avant de lire les opérandes suivants.
pub fn output_unwritable() -> bool {
    unsafe extern "C" { fn fcntl(fd: i32, command: i32, ...) -> i32; }
    let flags = unsafe { fcntl(1, 3) };
    flags < 0 || flags & 3 == 0
}
