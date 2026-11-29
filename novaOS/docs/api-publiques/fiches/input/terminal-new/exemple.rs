#![no_std]
use nova_cli::focused_input::{Decoder, Layout};
pub fn fresh() -> Decoder { Decoder::new(Layout::Us) }
