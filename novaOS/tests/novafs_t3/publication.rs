// SPDX-License-Identifier: MIT
//! Observation for the dedicated dual-writer guest only. Both notifications are
//! nonblocking. The P9 executor never waits for the client to exit.
use crate::runtime as rt;
use core::sync::atomic::{AtomicU8, Ordering};
static BARRIER: AtomicU8 = AtomicU8::new(0);
#[cfg(feature = "transactions-t3-death")]
pub fn arm() {
    BARRIER.store(1, Ordering::Relaxed);
}
fn marker(msg: &[u8]) {
    rt::call(rt::DEBUG_WRITE, msg.as_ptr() as u64, msg.len() as u64, 0);
}
#[cfg(feature = "transactions-t3-death")]
pub fn after_flush() {
    match BARRIER.load(Ordering::Relaxed) {
        1 => {
            BARRIER.store(2, Ordering::Relaxed);
            marker(b"T3 F1 confirmed");
            if rt::send_frame(rt::config(7), 0x54334631, &[], 0, false).is_err() {
                marker(b"T3 F1 notification lost")
            }
        }
        2 => {
            BARRIER.store(0, Ordering::Relaxed);
            let state = rt::call(rt::IPC_FEATURES, rt::config(9), rt::RECEIVE.into(), 1).status;
            if matches!(state, rt::REVOKED | rt::CLOSED | rt::DENIED) {
                marker(b"T3 F2 confirmed peer revoked")
            } else {
                marker(b"T3 F2 peer still live")
            }
        }
        _ => (),
    }
}

#[cfg(feature = "transactions-t3-prepare-death")]
pub fn arm_prepare() {
    BARRIER.store(3, Ordering::Relaxed);
}
#[cfg(feature = "transactions-t3-prepare-death")]
pub fn first_read() {
    if BARRIER
        .compare_exchange(3, 4, Ordering::Relaxed, Ordering::Relaxed)
        .is_ok()
    {
        marker(b"T3 PREPARE first disk read");
        if rt::send_frame(rt::config(7), 0x54335030, &[], 0, false).is_err() {
            marker(b"T3 PREPARE notification lost")
        }
    }
}
#[cfg(feature = "transactions-t3-prepare-death")]
pub fn end_prepare() {
    if BARRIER.swap(0, Ordering::Relaxed) == 4 {
        let state = rt::call(rt::IPC_FEATURES, rt::config(9), rt::RECEIVE.into(), 1).status;
        if matches!(state, rt::REVOKED | rt::DENIED | rt::CLOSED) {
            marker(b"T3 PREPARE returned peer revoked")
        }
    }
}
