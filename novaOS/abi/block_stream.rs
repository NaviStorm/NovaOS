// SPDX-License-Identifier: MIT
// One bounded descriptor in the existing 4 KiB mailbox. Each address is a
// logical sector within the already open volume and names one 4096-byte page.
pub const STREAM_PHASE: u8 = 4;
pub const FEATURE_STREAM: u32 = 4;
pub const STREAM_PAGES: usize = 4096 / 8;
pub fn stream_frame(op: u8, pages: usize) -> Wire {
    let mut f = blank(op);
    f[2] = STREAM_PHASE;
    put(&mut f, 4, pages as u32);
    f
}
pub fn stream_shape(f: &Wire) -> bool {
    let n = number(f, 4) as usize;
    matches!(f[1], READ | WRITE) && (1..=STREAM_PAGES).contains(&n) && *f == stream_frame(f[1], n)
}
pub fn stream_lbas(descriptor: &[u8]) -> impl Iterator<Item = u64> + '_ {
    descriptor
        .chunks_exact(8)
        .map(|v| u64::from_le_bytes(v.try_into().unwrap()))
}
pub fn stream_bounds(descriptor: &[u8], ratio: u64, sectors: u64) -> bool {
    if descriptor.is_empty()
        || descriptor.len() > 4096
        || !descriptor.len().is_multiple_of(8)
        || !matches!(ratio, 1 | 8)
    {
        return false;
    }
    stream_lbas(descriptor).enumerate().all(|(i, lba)| {
        lba >= 2 * ratio
            && lba % ratio == 0
            && lba.checked_add(ratio).is_some_and(|end| end <= sectors)
            && !stream_lbas(&descriptor[..i * 8]).any(|previous| previous == lba)
    })
}
/// Index zero identifies the descriptor. A control tag is never reused during
/// the session. Every previous mailbox element is consumed before a successor.
pub fn stream_tag(control: u64, index: usize) -> Option<u64> {
    if index > STREAM_PAGES {
        return None;
    }
    control
        .checked_mul((STREAM_PAGES + 1) as u64)?
        .checked_add(index as u64)
}
