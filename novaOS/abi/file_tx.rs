// SPDX-License-Identifier: MIT
//! Negotiated experimental file-v2 extension. Integers are little endian.
pub type Frame = [u8; 128];
pub const OP: u8 = 29;
pub const VERSION: u8 = 1;
pub const HELLO: u8 = 1;
pub const ID_NEW: u8 = 2;
pub const BEGIN: u8 = 3;
pub const DECLARE: u8 = 4;
pub const RESERVE: u8 = 5;
pub const WRITE: u8 = 6;
pub const READ: u8 = 7;
pub const PREPARE: u8 = 8;
pub const COMMIT: u8 = 9;
pub const ABORT: u8 = 10;
pub const QUERY: u8 = 11;
pub const ACK: u8 = 12;
pub const CREATE: u8 = 13;
pub const MKDIR: u8 = 14;
pub const REMOVE_FILE: u8 = 15;
pub const REMOVE_DIR: u8 = 16;
pub const RENAME_FREE: u8 = 17;
/// Transfer bytes from a declared readable file into a declared writable file.
pub const WRITE_FROM: u8 = 18;
pub const FEATURE_WRITE_FROM: u64 = 1;
pub const ISSUED: u8 = 1;
pub const DECLARING: u8 = 2;
pub const WAITING: u8 = 3;
pub const ACTIVE: u8 = 4;
pub const READY: u8 = 5;
pub const PUBLISHING: u8 = 6;
pub const COMMITTED: u8 = 7;
pub const ABORTED: u8 = 8;
pub const CONFLICT: u8 = 9;
pub const UNKNOWN: u8 = 10;
pub const DENIED: u8 = 5;
pub const INVALID: u8 = 3;
pub const LIMIT: u8 = 6;
pub const UNCERTAIN: u8 = 22;
pub const BUSY: u8 = 24;
pub const UNSUPPORTED: u8 = 25;
pub const STALE: u8 = 31;
pub const REPLAN: u8 = 32;
pub const HISTORY: u8 = 33;
pub const BODY: usize = 72;
pub const CAPACITY: usize = 128 - BODY;
pub const DATA: usize = CAPACITY - 8;
pub const EXCLUSIVE: u8 = 1;
pub const SUBTREE: u8 = 2;
pub fn word(f: &Frame, i: usize) -> u64 {
    u64::from_le_bytes(f[i..i + 8].try_into().unwrap())
}
pub fn set(f: &mut Frame, i: usize, v: u64) {
    f[i..i + 8].copy_from_slice(&v.to_le_bytes())
}
pub fn frame(session: u64, epoch: &[u8; 32], id: u64, op: u8) -> Frame {
    let mut f = [0; 128];
    f[..3].copy_from_slice(&[2, OP, op]);
    f[6] = VERSION;
    set(&mut f, 8, session);
    set(&mut f, 16, id);
    f[40..BODY].copy_from_slice(epoch);
    f
}
pub fn body(f: &Frame) -> Option<&[u8]> {
    let n = u16::from_le_bytes([f[4], f[5]]) as usize;
    let end = BODY.checked_add(n)?;
    if f[0] != 2
        || f[1] != OP
        || f[3] != 0
        || f[6] != VERSION
        || f[7] != 0
        || f.get(end..)?.iter().any(|&v| v != 0)
    {
        return None;
    }
    f.get(BODY..end)
}
pub fn put(f: &mut Frame, b: &[u8]) -> bool {
    if b.len() > CAPACITY {
        return false;
    }
    f[BODY..].fill(0);
    f[4..6].copy_from_slice(&(b.len() as u16).to_le_bytes());
    f[BODY..BODY + b.len()].copy_from_slice(b);
    true
}
