#![no_std]
use nova_cli::focused_input::Decoder;
pub fn retired(d: &Decoder) -> bool { d.closed() }
