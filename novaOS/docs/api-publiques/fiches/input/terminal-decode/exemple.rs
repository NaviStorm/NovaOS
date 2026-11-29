#![no_std]
use nova_cli::{focused_input::{Decoder, Key, Layout}, runtime as rt};

pub fn decode_fixture() -> rt::Result<()> {
    let mut decoder = Decoder::new(Layout::Fr);
    let event = [1, 1, 4, 0, 9, 0, 0, 0];
    assert_eq!(decoder.receive(1, 1, &event)?, Key::Char('q'));
    Ok(())
}
