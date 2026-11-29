// SPDX-License-Identifier: MIT
//! Private crash fixture after a successful lower block reply and before forwarding it.
use crate::runtime as rt;

#[cfg(all(t4_relay_f1, t4_relay_f2))]
compile_error!("select one block relay failure");

pub fn after_flush(count: &mut u64) {
    *count += 1;
    // These are ordinals in the frozen fixture, checked again by the host against
    // the service's publication markers, the actual disk counters and the reader.
    let (ordinal, code, marker): (u64, u64, &[u8]) = if cfg!(t4_relay_f1) {
        (22, 91, b"T4 BLOCK RELAY EXIT F1")
    } else {
        (23, 92, b"T4 BLOCK RELAY EXIT F2")
    };
    if *count == ordinal {
        rt::call(rt::DEBUG_WRITE, marker.as_ptr() as u64, marker.len() as u64, 0);
        rt::exit(code);
    }
}
