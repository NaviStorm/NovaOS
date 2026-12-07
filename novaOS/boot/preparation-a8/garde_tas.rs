// SPDX-License-Identifier: MIT
//! Dans le noyau, le lecteur de la page temporaire tient déjà le verrou du tas.
//! Différer le diagnostic jusqu'au retrait pour pouvoir utiliser le harnais Rust.
use std::alloc::{GlobalAlloc, Layout, System};
use std::cell::Cell;

thread_local! {
    static LECTURE: Cell<bool> = const { Cell::new(false) };
    static REENTRANT: Cell<bool> = const { Cell::new(false) };
}

pub fn lecture(active: bool) {
    LECTURE.set(active);
    if !active {
        assert!(
            !REENTRANT.replace(false),
            "accès au tas sous le verrou du mappeur"
        );
    }
}

fn verifier() {
    if LECTURE.get() {
        REENTRANT.set(true);
    }
}

struct Garde;

#[global_allocator]
static GARDE: Garde = Garde;

// Les pointeurs et leur disposition sont toujours transmis tels quels à System.
unsafe impl GlobalAlloc for Garde {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        verifier();
        unsafe { System.alloc(layout) }
    }

    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        verifier();
        unsafe { System.dealloc(ptr, layout) }
    }
}
