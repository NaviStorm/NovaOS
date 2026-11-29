#![no_std]
use nova_cli::{focused_input::{Focus, Layout}, runtime as rt};

pub fn open_keyboard(receive_capability: u64) -> rt::Result<Focus> {
    Focus::from_endpoint(receive_capability, Layout::Us)
}
