// SPDX-License-Identifier: MIT
//! Guest-only qualification with the original T3 capability and receipt paths.
use nova_cli::{
    fileapi::{
        Client,
        transactions::{Channel, wire as w},
    },
    protocol as file, runtime as rt,
};

pub fn run(c: &mut Client) -> rt::Result<()> {
    let source = match c.open(b"/f4194304", file::READABLE) {
        Err(file::NOT_FOUND) => return Ok(()),
        result => result?,
    };
    let dst = c.open(b"/t5out", file::WRITABLE | file::CREATE)?;
    let mark = c.open(b"/t5mark", file::WRITABLE | file::CREATE)?;
    let channel = Channel::negotiate(c)?;
    let before = file::word(&c.info()?, file::PAYLOAD + 72);
    let t = channel.id_new(c)?;
    channel.call(c, t.id, w::BEGIN, 0, 0, &[])?;
    for (h, x) in [(source, 0), (dst, 1), (mark, 1)] {
        channel.call(c, t.id, w::DECLARE, h, x, &[])?;
    }
    let held = channel.call(c, t.id, w::RESERVE, 0, 0, &[])?;
    if w::word(&held, 24) != u64::from(w::ACTIVE) {
        return Err(rt::REFUSED);
    }
    let mut payload = [0u8; 16];
    payload[8..].copy_from_slice(b"4MiBdone");
    channel.call(c, t.id, w::WRITE, 1, mark, &payload)?;
    channel.write_from(c, &t, 2, dst, source, 0, 0, 4 << 20)?;
    // The exact action can be replayed without another private write.
    channel.write_from(c, &t, 2, dst, source, 0, 0, 4 << 20)?;
    let prepared = channel.call(c, t.id, w::PREPARE, 0, 0, &[])?;
    if w::word(&prepared, 24) != u64::from(w::READY) {
        return Err(rt::REFUSED);
    }
    let done = channel.call(c, t.id, w::COMMIT, 0, 0, &[])?;
    let again = channel.call(c, t.id, w::COMMIT, 0, 0, &[])?;
    if w::word(&done, 24) != u64::from(w::COMMITTED)
        || done != again
        || w::word(&done, 32) != before + 1
        || w::body(&channel.query(c, &t)?) != w::body(&done)
    {
        return Err(rt::REFUSED);
    }
    channel.call(
        c,
        t.id,
        w::ACK,
        0,
        0,
        w::body(&done).ok_or(rt::BAD_ARGUMENT)?,
    )?;
    for h in [mark, dst, source] {
        c.close(h)?;
    }
    let msg = alloc::format!(
        "T5 explicit bytes=4194304 objects=2 before={before} generation={} commit_replay=1",
        w::word(&done, 32)
    );
    rt::value(rt::call(
        rt::DEBUG_WRITE,
        msg.as_ptr() as u64,
        msg.len() as u64,
        0,
    ))?;
    Ok(())
}
