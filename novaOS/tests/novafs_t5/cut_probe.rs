// SPDX-License-Identifier: MIT
//! File-service termination in the disposable T5 fault-injection image only.
use crate::runtime;
use core::sync::atomic::{AtomicU8, Ordering::Relaxed};
use novafs::{Device, Engine, Error, Kind};

static CUT: AtomicU8 = AtomicU8::new(0);
static BARRIERS: AtomicU8 = AtomicU8::new(0);

pub fn arm<D: Device>(fs: &Engine<D>) -> novafs::Result<()> {
    let selector = fs.stat("/t5cut")?;
    if selector.kind != Kind::File || selector.size != 1 {
        return Err(Error::Invalid("sélecteur d'injection T5"));
    }
    let bytes = fs.inspect_id(selector.id, 0, 1)?;
    let &[stage @ 1..=4] = bytes.as_slice() else {
        return Err(Error::Invalid("frontière d'injection T5"));
    };
    BARRIERS.store(0,Relaxed);
    CUT.store(stage, Relaxed);
    Ok(())
}

fn stop(stage: u8, witness: &[u8]) {
    if CUT.compare_exchange(stage,0,Relaxed,Relaxed).is_ok() {
        runtime::call(runtime::DEBUG_WRITE,witness.as_ptr() as u64,witness.len() as u64,0);
        runtime::exit(92+u64::from(stage));
    }
}
pub fn dependencies(pages: usize) {
    if pages == 512 {stop(1,b"T5 cut grouped dependencies 512");}
}
pub fn anchor(block: u64) {
    if block < 2 && BARRIERS.load(Relaxed)==1 {stop(3,b"T5 cut anchor completed");}
}
pub fn barrier() {
    if CUT.load(Relaxed)!=0 {
        match BARRIERS.fetch_add(1,Relaxed) {
            0=>stop(2,b"T5 cut F1 completed"),
            1=>stop(4,b"T5 cut F2 completed"),
            _=>runtime::exit(runtime::BAD_ARGUMENT)
        }
    }
}
