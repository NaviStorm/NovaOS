// SPDX-License-Identifier: MPL-2.0
//! One real allocation failure at admission, scoped to the thread under test.
#![cfg(feature = "experimental-transactions")]
extern crate alloc;
#[allow(dead_code)]
#[path = "../../novaOS/user/novafs/transactions.rs"]
mod transactions;
#[allow(dead_code)]
#[path = "../../novaOS/abi/file_tx.rs"]
mod tx_wire;
use novafs::{Engine, Ids, device::SimDevice, time::Atime};
use std::alloc::{GlobalAlloc, Layout, System};
use std::cell::Cell;
thread_local! {static FAIL:Cell<bool>=const{Cell::new(false)};}
struct Fault;
// Safety: all successful allocations and matching frees use the same System allocator.
unsafe impl GlobalAlloc for Fault {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        if FAIL.try_with(|f| f.replace(false)).unwrap_or(false) {
            std::ptr::null_mut()
        } else {
            unsafe { System.alloc(l) }
        }
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
        unsafe { System.dealloc(p, l) }
    }
}
#[global_allocator]
static TEST_ALLOC: Fault = Fault;
#[test]
fn allocation_failure_reserves_neither_ticket_nor_volume() {
    let ids = Ids {
        fs: [1; 16],
        lv: [2; 16],
    };
    let epoch = [3; 32];
    let dev = SimDevice::new(256, 512).unwrap();
    let ctl = dev.control();
    let mut fs = Engine::format_p9(dev, ids, Atime::No, None).unwrap();
    let initial = fs.receipt();
    let mut auth = transactions::Authority::new(epoch, Default::default()).unwrap();
    let issue = tx_wire::frame(1, &epoch, 0, tx_wire::ID_NEW);
    ctl.trace(None, None);
    FAIL.with(|v| v.set(true));
    let r = auth.request(&mut fs, 1, &issue, |_| None, |_| false);
    assert_eq!(r[3], 13);
    assert_eq!(initial, fs.receipt());
    assert!(!auth.pending());
    let ok = auth.request(&mut fs, 1, &issue, |_| None, |_| false);
    assert_eq!(ok[3], 0);
    assert_eq!(tx_wire::word(&ok, 16), 1);
    assert!(ctl.events().is_empty());
}
