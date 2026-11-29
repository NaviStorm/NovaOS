#![no_std]
use nova_cli::{focused_input::{Focus, Key}, runtime as rt};

pub fn poll(focus: &mut Focus) -> rt::Result<Option<Key>> {
    match focus.wait(0) {
        Err(rt::WOULD_BLOCK) => Ok(None),
        other => other.map(Some),
    }
}
