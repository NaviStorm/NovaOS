// SPDX-License-Identifier: MPL-2.0
//! Group reads only from a file proven identical to the committed source.
//! The destination is always written into the transaction's private view.
use super::*;
use crate::{BLOCK_BYTES as PAGE, Block};

pub(super) fn copy_committed<D: Device>(
    engine: &Engine<D>, tx: &mut Tx<D>, src: Stat, target: u64, at: u64,
) -> Result<()> {
    let count = src.size.div_ceil(PAGE as u64);
    let width = engine.backing().group_pages().min(usize::try_from(count).unwrap_or(usize::MAX));
    let size = width.checked_mul(PAGE).ok_or(Error::NoMemory)?;
    let mut buffer = Zeroizing::new(Vec::<u8>::new());
    buffer.try_reserve_exact(size).map_err(|_| Error::NoMemory)?;
    buffer.resize(size, 0);
    let mut blocks = Vec::new();
    let mut refs = Vec::new();
    blocks.try_reserve_exact(width).map_err(|_| Error::NoMemory)?;
    refs.try_reserve_exact(width).map_err(|_| Error::NoMemory)?;
    let mut run = data::first_extent(engine, src.id, 0)?;
    let mut window = 0;
    while window < count {
        let end = window + (count - window).min(width as u64);
        let len = (end - window) as usize * PAGE;
        let bytes = &mut buffer[..len];
        bytes.fill(0);
        let pages = bytes.as_chunks_mut::<PAGE>().0;
        let mut start = 0;
        let mut cursor = window;
        while let Some((first, extent)) = run.as_ref() {
            if *first >= end { break; }
            let run_end = extent.end(*first)?;
            if run_end <= cursor || run_end > count {
                return Err(Error::Corrupt("extent hors du fichier"));
            }
            if *first > cursor {
                read(engine, &mut refs, &mut blocks, pages, start)?;
                start = (*first - window) as usize;
            }
            for logical in cursor.max(*first)..run_end.min(end) {
                let reference = extent.reference((logical - *first) as usize);
                blocks.push(reference.block);
                refs.push(reference);
            }
            cursor = run_end;
            if run_end > end { break; }
            run = data::first_extent(engine, src.id, run_end)?;
        }
        read(engine, &mut refs, &mut blocks, pages, start)?;
        let offset = window * PAGE as u64;
        let used = (src.size - offset).min(len as u64) as usize;
        if bytes[used..].iter().any(|&v| v != 0) {
            return Err(Error::Corrupt("suffixe du fichier non nul"));
        }
        let mut dest = at + offset;
        for chunk in bytes[..used].chunks(MAX_IO) {
            let next = data::write_end(dest, chunk)?;
            data::stage_write(tx, dest, chunk, next, |v| by_id(v, target))?;
            dest = next;
        }
        window = end;
    }
    Ok(())
}

fn read<D: Device>(engine: &Engine<D>, refs: &mut Vec<Ref>, blocks: &mut Vec<u64>,
                   pages: &mut [Block], start: usize) -> Result<()> {
    engine.read_references(refs, blocks, &mut pages[start..start + refs.len()])?;
    refs.clear();
    blocks.clear();
    Ok(())
}
