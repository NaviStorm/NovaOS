#![no_std]
use nova_cli::{fileapi::Client, protocol, runtime};

pub fn free_blocks(volume: &mut Client) -> runtime::Result<u64> {
    let frame = volume.info()?;
    if protocol::length(&frame) != 83 {
        return Err(protocol::CORRUPT);
    }
    Ok(protocol::word(&frame, protocol::PAYLOAD + 48))
}
