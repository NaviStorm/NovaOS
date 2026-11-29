#![no_std]
use nova_cli::focused_input::{Decoder, Key};
pub fn pending(d: &mut Decoder) -> Option<Key> { d.buffered() }
