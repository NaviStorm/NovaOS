#![no_std]
use nova_cli::{focused_input::{Focus, Layout}, runtime as rt};

pub fn open_french() -> rt::Result<Focus> { Focus::bootstrap(Layout::Fr) }
