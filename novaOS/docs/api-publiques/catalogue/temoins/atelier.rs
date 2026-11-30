use std::fs::File;
use std::io::{Read, Seek, Write};
use std::os::fd::AsRawFd;
use std::process::ExitCode;

unsafe extern "C" {
    fn fsync(fd: i32) -> i32;
    fn getuid() -> u32;
}

fn check() -> std::io::Result<bool> {
    let path = std::env::args_os().nth(1).expect("output path");
    let mut file = File::options().create_new(true).read(true).write(true).open(path)?;
    file.write_all(b"NOVA")?;
    // file owns the descriptor until the call completes. getuid has no arguments.
    if unsafe { fsync(file.as_raw_fd()) } != 0 {
        return Err(std::io::Error::last_os_error());
    }
    file.rewind()?;
    let mut bytes = [0; 4];
    file.read_exact(&mut bytes)?;
    let uid = unsafe { getuid() };
    let same = std::thread::spawn(move || (unsafe { getuid() }) == uid && &bytes == b"NOVA");
    Ok(same.join().unwrap_or(false))
}

fn main() -> ExitCode {
    if check().unwrap_or(false) { ExitCode::SUCCESS } else { ExitCode::FAILURE }
}
