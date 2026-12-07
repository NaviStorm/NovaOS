//! Entrée de l'application C/C++. Le synchroniseur appartient au banc de retrait.
#![no_std]
#![no_main]
extern crate nova_system;
#[allow(dead_code)]
#[path = "../storage/runtime.rs"]
mod runtime;
unsafe extern "C" {
    #[cfg(ethernet_tcp)]
    fn tcp_application_b(tx: u64, rx: u64) -> u64;
    #[cfg(not(ethernet_tcp))]
    fn udp_application_b(tx: u64, rx: u64) -> u64;
}
#[unsafe(no_mangle)]
extern "C" fn udp_fixture_wait_for_receiver(family: u8) -> u64 {
    for _ in 0..250_000 {
        if runtime::config(15) >= u64::from(family) {
            return 0;
        }
        if let Err(e) = runtime::value(runtime::call(runtime::THREAD_YIELD, 0, 0, 0)) {
            return e;
        }
    }
    runtime::TIMED_OUT
}
#[unsafe(no_mangle)]
extern "C" fn udp_fixture_revoke() -> u64 {
    use core::sync::atomic::{AtomicU64, Ordering};
    unsafe {
        (&*(0x401000 as *const AtomicU64).add(13)).store(1, Ordering::Release);
    }
    for _ in 0..250_000 {
        if runtime::config(14) == 1 {
            return match runtime::receive_for(runtime::config(2), 0) {
                Err(runtime::DENIED | runtime::REVOKED) => 0,
                _ => runtime::REFUSED,
            };
        }
        if let Err(e) = runtime::value(runtime::call(runtime::THREAD_YIELD, 0, 0, 0)) {
            return e;
        }
    }
    runtime::TIMED_OUT
}
#[unsafe(no_mangle)]
extern "C" fn run() -> ! {
    #[cfg(ethernet_tcp)]
    use tcp_application_b as entry;
    #[cfg(not(ethernet_tcp))]
    use udp_application_b as entry;
    runtime::exit(unsafe { entry(runtime::config(1), runtime::config(2)) })
}
