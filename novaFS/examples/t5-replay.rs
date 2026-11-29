// SPDX-License-Identifier: MPL-2.0
//! Offline replay of the archived ArmVirt 512-byte sector volume via stdin.
extern crate alloc;
#[allow(dead_code)]
#[path = "../../novaOS/user/novafs/files/tmp_store.rs"]
mod tmp_store;
use novafs::{Device, Engine, Mode, codec::Anchor, device::SimDevice};
use std::io::{self, Read};

fn main() -> novafs::Result<()> {
    let mut raw = Vec::new();
    io::stdin().read_to_end(&mut raw)?;
    let disk = SimDevice::from_bytes(&raw, 512)?;
    let image = disk.control().snapshot();
    let ids = Anchor::decode(&disk.read(0)?, 0)?.ids;
    let mut fs = Engine::mount_current(disk, ids, Mode::ReadWrite)?;
    let before = fs.accounting()?;
    println!(
        "generation={} available={} maintenance={} recoverable={}",
        fs.generation(),
        before.available_blocks,
        before.maintenance_reserved,
        before.recoverable_blocks
    );
    fs.unlink("/bloc20")?;
    while fs.collect()? {}
    fs.create("/reprise")?;
    fs.verify()?;
    println!(
        "direct unlink, collection, create verified at generation {}",
        fs.generation()
    );
    for i in 1..=32u8 {
        let mut fs = Engine::mount_current(image.device(), ids, Mode::ReadWrite)?;
        let store = tmp_store::Store::mount(&mut fs)?;
        let mut owner = [i; 32];
        owner[16..24].copy_from_slice(&((1u64 << 63) + 9).to_le_bytes());
        let g = fs.generation();
        let v = store.create(&mut fs, owner);
        println!(
            "owner_seed={i} admission={v:?} publications={} available={}",
            fs.generation() - g,
            fs.accounting()?.available_blocks
        );
    }
    Ok(())
}
