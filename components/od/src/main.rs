#![cfg_attr(target_os = "none", no_std)]
#![cfg_attr(target_os = "none", no_main)]
extern crate alloc;
mod args;
mod docs;
#[allow(dead_code)]
#[path = "../../libraries/documentation.rs"]
mod documentation;
mod engine;
mod float;
#[cfg(target_os = "none")]
mod guest;
#[cfg(not(target_os = "none"))]
mod host;
#[cfg(not(target_os = "none"))]
mod platform;

#[cfg(not(target_os = "none"))]
fn main() {
    host::main()
}
