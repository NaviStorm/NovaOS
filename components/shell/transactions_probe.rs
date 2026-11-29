// SPDX-License-Identifier: MIT
//! Executed only in the test image of the 6F.1 virtual-volume profile.
use nova_cli::{
    fileapi::{
        Client,
        transactions::{Channel, wire as w},
    },
    protocol, runtime as rt,
};
fn signal(slot: usize, tag: u64) -> rt::Result<()> {
    rt::send_for(rt::config(slot), tag, &[], 2500)
}
fn wait(slot: usize, tag: u64) -> rt::Result<()> {
    let r = rt::receive_for(rt::config(slot), 2500)?;
    if r.kind != 1 || r.len != 0 || r.tag != tag {
        return Err(rt::REFUSED);
    }
    Ok(())
}
fn lab_mark(msg: &[u8]) {
    rt::call(rt::DEBUG_WRITE, msg.as_ptr() as u64, msg.len() as u64, 0);
}
fn give_alias(source: u64, rights: u32) -> rt::Result<()> {
    let offer = rt::GiveV1 {
        version: rt::VERSION,
        size: 48,
        timeout: 2500,
        source,
        tag: u64::from(rights),
        rights,
        mode: 1,
        reserved: 0,
    };
    rt::value(rt::call(
        rt::IPC_GIVE,
        rt::config(16),
        (&raw const offer) as u64,
        48,
    ))
    .map(|_| ())
}
pub fn alias() -> rt::Result<()> {
    let get = |rights: u32| -> rt::Result<u64> {
        let m = rt::receive_options(rt::config(16), 2500, 1)?;
        if m.kind != 3 || m.aux != rights.into() || m.tag != rights.into() {
            return Err(rt::DENIED);
        }
        Ok(m.handle)
    };
    let mut scoped = Client::scoped_ports((get(rt::SEND)?, get(rt::RECEIVE)?));
    wait(16, 4)?;
    if scoped.read(1, 0, &mut [0; 3]) != Err(protocol::BUSY) {
        return Err(rt::REFUSED);
    }
    signal(17, 5)?;
    wait(16, 6)?;
    let mut bytes = [0; 7];
    if scoped.read(1, 0, &mut bytes)? != 7 || bytes != *b"alphaT3" {
        return Err(rt::REFUSED);
    }
    if scoped.write(1, 0, b"X") != Err(rt::DENIED) {
        return Err(rt::REFUSED);
    }
    signal(17, 7)?;
    wait(16, 8)?;
    Ok(())
}
fn decision_credits(c: &mut Client, channel: &Channel) -> rt::Result<()> {
    let mut ids = [0; 8];
    for id in &mut ids {
        *id = channel.id_new(c)?.id;
        channel.call(c, *id, w::BEGIN, 0, 0, &[])?;
        channel.call(c, *id, w::ABORT, 0, 0, &[])?;
    }
    if !matches!(channel.id_new(c), Err(rt::LIMIT)) {
        return Err(rt::REFUSED);
    }
    for id in ids {
        if w::word(&channel.call(c, id, w::QUERY, 0, 0, &[])?, 24) != w::ABORTED.into() {
            return Err(rt::REFUSED);
        }
        channel.call(c, id, w::ACK, 0, 0, &[])?;
    }
    lab_mark(b"T3 decisions 8 retained quota refused 8 acknowledged");
    Ok(())
}
fn subtree(c: &mut Client, channel: &Channel, root: u64, file: u64) -> rt::Result<()> {
    let t = channel.id_new(c)?;
    channel.call(c, t.id, w::BEGIN, 0, 0, &[])?;
    channel.call(
        c,
        t.id,
        w::DECLARE,
        root,
        u64::from(w::SUBTREE | w::EXCLUSIVE),
        &[],
    )?;
    if w::word(&channel.call(c, t.id, w::RESERVE, 0, 0, &[])?, 24) != w::ACTIVE.into()
        || c.simple(protocol::STAT, file) != Err(protocol::BUSY)
    {
        return Err(rt::REFUSED);
    }
    channel.call(c, t.id, w::CREATE, 1, root, b"t3-private")?;
    // A private create remains invisible and abort releases the predicate.
    channel.call(c, t.id, w::PREPARE, 0, 0, &[])?;
    channel.call(c, t.id, w::ABORT, 0, 0, &[])?;
    channel.call(c, t.id, w::ACK, 0, 0, &[])?;
    if c.open(b"/t3-private", protocol::READABLE) != Err(protocol::NOT_FOUND) {
        return Err(rt::REFUSED);
    }
    let pinned = channel.id_new(c)?;
    channel.call(c, pinned.id, w::BEGIN, 0, 0, &[])?;
    channel.call(
        c,
        pinned.id,
        w::DECLARE,
        root,
        u64::from(w::SUBTREE | w::EXCLUSIVE),
        &[],
    )?;
    channel.call(c, pinned.id, w::RESERVE, 0, 0, &[])?;
    if channel.call(c, pinned.id, w::REMOVE_FILE, 1, root, b"t3a") != Err(w::REPLAN.into())
        || w::word(&channel.query(c, &pinned)?, 24) != u64::from(w::ABORTED)
    {
        return Err(rt::REFUSED);
    }
    channel.call(c, pinned.id, w::ACK, 0, 0, &[])?;
    lab_mark(b"T3 pinned remove aborted reservations released");
    Ok(())
}
pub fn run(c: &mut Client) -> rt::Result<()> {
    let channel = Channel::negotiate(c)?;
    let rw = protocol::READABLE | protocol::WRITABLE | protocol::CREATE;
    let a = c.open(b"/t3a", rw)?;
    let b = c.open(b"/t3b", rw)?;
    let contested = c.open(b"/marque", protocol::READABLE | protocol::WRITABLE)?;
    #[cfg(feature = "transactions-t3-death")]
    let shared_write_key = c.open(b"/peerpub", protocol::WRITABLE)?;
    wait(19, 9)?;
    // An old file-v2 uploader must receive BUSY before it can queue behind itself.
    c.write(a, 0, b"before")?;
    let legacy = channel.id_new(c)?;
    channel.call(c, legacy.id, w::BEGIN, 0, 0, &[])?;
    channel.call(c, legacy.id, w::DECLARE, b, 1, &[])?;
    if channel.call(c, legacy.id, w::RESERVE, 0, 0, &[]) != Err(protocol::BUSY)
        || w::word(&channel.query(c, &legacy)?, 24) != u64::from(w::DECLARING)
    {
        return Err(rt::REFUSED);
    }
    c.sync(a)?;
    if channel.call(c, legacy.id, w::RESERVE, 0, 0, &[]) != Err(u64::from(w::STALE)) {
        return Err(rt::REFUSED);
    }
    channel.call(c, legacy.id, w::ACK, 0, 0, &[])?;
    decision_credits(c, &channel)?;
    let root = c.directory(0, b"/", protocol::DIR_ALL)?;
    subtree(c, &channel, root, a)?;
    let mut grant = crate::capabilities::Grant::new();
    grant.delegate(c, protocol::FILE_VIEW, a, &[])?;
    give_alias(grant.channels.0, rt::SEND)?;
    give_alias(grant.channels.1, rt::RECEIVE)?;
    signal(18, 1)?;
    wait(19, 2)?;
    // The reader holds /marque. Its S reservation must exclude a later root-subtree X.
    let tree = channel.id_new(c)?;
    channel.call(c, tree.id, w::BEGIN, 0, 0, &[])?;
    channel.call(
        c,
        tree.id,
        w::DECLARE,
        root,
        u64::from(w::SUBTREE | w::EXCLUSIVE),
        &[],
    )?;
    if w::word(&channel.call(c, tree.id, w::RESERVE, 0, 0, &[])?, 24) != w::WAITING.into() {
        return Err(rt::REFUSED);
    }
    channel.call(c, tree.id, w::ABORT, 0, 0, &[])?;
    channel.call(c, tree.id, w::ACK, 0, 0, &[])?;
    let shared = channel.id_new(c)?;
    channel.call(c, shared.id, w::BEGIN, 0, 0, &[])?;
    channel.call(c, shared.id, w::DECLARE, contested, 0, &[])?;
    if w::word(&channel.call(c, shared.id, w::RESERVE, 0, 0, &[])?, 24) != u64::from(w::ACTIVE) {
        return Err(rt::REFUSED);
    }
    channel.call(c, shared.id, w::ABORT, 0, 0, &[])?;
    channel.call(c, shared.id, w::ACK, 0, 0, &[])?;
    let mut before = protocol::word(&c.info()?, protocol::PAYLOAD + 72);
    let mut t = channel.id_new(c)?;
    let current_id = core::cell::Cell::new(t.id);
    let mut calls = 1u64;
    let mut call = |c: &mut Client, op, x, y, body: &[u8]| {
        calls += 1;
        channel.call(c, current_id.get(), op, x, y, body)
    };
    call(c, w::BEGIN, 0, 0, &[])?;
    call(c, w::DECLARE, a, 1, &[])?;
    call(c, w::DECLARE, b, 1, &[])?;
    call(c, w::DECLARE, contested, 1, &[])?;
    #[cfg(feature = "transactions-t3-death")]
    call(c, w::DECLARE, shared_write_key, 1, &[])?;
    let reserved = call(c, w::RESERVE, 0, 0, &[])?;
    if w::word(&reserved, 24) != w::WAITING.into() {
        return Err(rt::REFUSED);
    }
    signal(16, 4)?;
    wait(17, 5)?;
    signal(18, 3)?;
    let mut admitted = false;
    for _ in 0..512 {
        if w::word(&call(c, w::QUERY, 0, 0, &[])?, 24) == w::ACTIVE.into() {
            admitted = true;
            break;
        }
    }
    if !admitted {
        lab_mark(b"T3 timeout waiting grant");
        return Err(rt::TIMED_OUT);
    }
    if c.sync(a) != Err(protocol::BUSY) {
        return Err(rt::REFUSED);
    }
    let mut body = [0u8; 15];
    body[8..].copy_from_slice(b"alphaT3");
    #[cfg(feature = "transactions-t3-death")]
    {
        if call(c, w::WRITE, 1, a, &body) != Err(w::STALE.into()) {
            return Err(rt::REFUSED);
        }
        call(c, w::ACK, 0, 0, &[])?;
        before = protocol::word(&c.info()?, protocol::PAYLOAD + 72);
        t = channel.id_new(c)?;
        current_id.set(t.id);
        call(c, w::BEGIN, 0, 0, &[])?;
        for key in [a, b, contested] {
            call(c, w::DECLARE, key, 1, &[])?;
        }
        if w::word(&call(c, w::RESERVE, 0, 0, &[])?, 24) != w::ACTIVE.into() {
            return Err(rt::REFUSED);
        }
        lab_mark(b"T3 writer stale retry on fresh head");
    }
    call(c, w::WRITE, 1, a, &body)?;
    call(c, w::WRITE, 1, a, &body)?;
    body[8..].copy_from_slice(b"bravoT3");
    call(c, w::WRITE, 2, b, &body)?;
    let mut read = [0u8; 9];
    read[8] = 7;
    let priv_view = call(c, w::READ, 3, a, &read)?;
    if w::body(&priv_view) != Some(b"alphaT3".as_slice()) {
        return Err(rt::REFUSED);
    }
    call(c, w::PREPARE, 0, 0, &[])?;
    // Leave ten COMMIT replies unread on the same eight-deposit endpoint.
    // The final subsequent request cannot be consumed before the preceding decisions.
    for _ in 0..10 {
        channel.submit_commit(c, &t)?;
    }
    let (queued, result) = channel.reconcile(c, &t)?;
    if queued != 8 {
        return Err(rt::REFUSED);
    }
    let again = call(c, w::COMMIT, 0, 0, &[])?;
    let query = channel.query(c, &t)?;
    if w::word(&result, 24) != w::COMMITTED.into()
        || w::word(&result, 32) != before + 1
        || w::body(&result) != w::body(&query)
        || w::body(&result) != w::body(&again)
    {
        return Err(rt::REFUSED);
    }
    channel.call(c, t.id, w::ACK, 0, 0, w::body(&result).unwrap())?;
    if channel.query(c, &t) != Err(w::HISTORY.into()) {
        return Err(rt::REFUSED);
    }
    signal(16, 6)?;
    wait(17, 7)?;
    signal(16, 8)?;
    grant.release(c)?;
    let mut released = false;
    for _ in 0..512 {
        match c.close(a) {
            Ok(()) => {
                released = true;
                break;
            }
            Err(protocol::BUSY) => (),
            Err(e) => return Err(e),
        }
    }
    if !released {
        lab_mark(b"T3 timeout releasing delegate");
        return Err(rt::TIMED_OUT);
    }
    c.close(b)?;
    c.close(contested)?;
    c.simple(protocol::DIR_CLOSE, root)?;
    #[cfg(feature = "transactions-t3-death")]
    c.close(shared_write_key)?;
    lab_mark(b"T3 root subtree verified metadata BUSY private name aborted");
    let metric = alloc::format!(
        "T3 PUBLICATION before={} after={} transaction_requests={} keys=2 legacy_busy=1 replay=1 private_read=1 peer_sdk=1 queued=1 death_wakeup=1 pending_replies={} commits_without_wait=10 delegated_alias=1 clients=3 shared_pair=1 legacy_stage=1",
        before,
        w::word(&result, 32),
        calls + 14 + u64::from(cfg!(feature = "transactions-t3-death")),
        queued
    );
    rt::value(rt::call(
        rt::DEBUG_WRITE,
        metric.as_ptr() as u64,
        metric.len() as u64,
        0,
    ))?;
    Ok(())
}
