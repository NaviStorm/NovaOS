// SPDX-License-Identifier: MIT
#![no_std]
#![no_main]
use nova_system::{ipc::Endpoint, raw};
#[cfg(target_arch = "aarch64")]
core::arch::global_asm!(
    ".section .text.demo,\"ax\"",
    ".global _start",
    "_start:",
    "bl run",
    "brk #0"
);
#[cfg(target_arch = "x86_64")]
core::arch::global_asm!(
    ".section .text.demo,\"ax\"",
    ".global _start",
    "_start:",
    "call run",
    "ud2"
);
unsafe extern "C" {
    fn t3_reader(requests: u64, replies: u64) -> u64;
}
static mut IMAGE_DATA: u64 = 1;
fn config(slot: usize) -> u64 {
    // The trusted launcher maps the read-only bootstrap words.
    unsafe { (0x401000 as *const u64).add(slot).read_volatile() }
}
#[unsafe(no_mangle)]
extern "C" fn t3_signal(tag: u64) -> u64 {
    let ep = core::mem::ManuallyDrop::new(unsafe { Endpoint::from_raw_owned(config(19)) });
    ep.send(tag, &[], 2500).map_or_else(|e| e.0, |()| 0)
}
#[unsafe(no_mangle)]
extern "C" fn t3_wait(tag: u64) -> u64 {
    let ep = core::mem::ManuallyDrop::new(unsafe { Endpoint::from_raw_owned(config(18)) });
    ep.receive(2500).map_or_else(
        |e| e.0,
        |m| {
            if m.kind == 1 && m.len == 0 && m.tag == tag {
                0
            } else {
                raw::BAD_ARGUMENT
            }
        },
    )
}
#[unsafe(no_mangle)]
extern "C" fn t3_observe_phase(tag: u64) -> u64 {
    let ep = core::mem::ManuallyDrop::new(unsafe { Endpoint::from_raw_owned(config(0)) });
    match ep.receive(2500) {
        Ok(m)
            if m.tag == tag
                && matches!(tag, 0x54334631 | 0x54335030)
                && m.len == 0
                && m.kind == 1 =>
        {
            let mark = if tag == 0x54335030 {
                b"T3 CLIENT exit during PREPARE".as_slice()
            } else {
                b"T3 CLIENT exit after F1".as_slice()
            };
            unsafe { raw::call(raw::DEBUG_WRITE, mark.as_ptr() as u64, mark.len() as u64, 0) };
            exit(0)
        }
        Ok(_) => raw::BAD_ARGUMENT,
        Err(e) => e.0,
    }
}
fn exit(code: u64) -> ! {
    unsafe { raw::call(raw::PROCESS_EXIT, code, 0, 0) };
    loop {
        core::hint::spin_loop()
    }
}
#[unsafe(no_mangle)]
extern "C" fn run() -> ! {
    let tx = unsafe { raw::call(raw::IPC_BOOTSTRAP, 0, 0, 0) };
    if tx.status != 0 || unsafe { (&raw const IMAGE_DATA).read_volatile() } != 1 {
        exit(3)
    }
    let result = unsafe { t3_reader(tx.value, config(0)) };
    let mark = if result == 0 {
        b"T3 PEER C11 C++20 READY exit".as_slice()
    } else {
        b"T3 PEER FAILED".as_slice()
    };
    unsafe { raw::call(raw::DEBUG_WRITE, mark.as_ptr() as u64, mark.len() as u64, 0) };
    exit(result)
}
#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    exit(3)
}
