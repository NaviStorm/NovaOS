// SPDX-License-Identifier: MIT
//! Experimental client over the mounted file-v2 endpoint pair.
use super::{Client, rt};
#[allow(dead_code)]
#[path = "../../abi/file_tx.rs"]
pub mod wire;
use wire as w;
#[derive(Clone, Copy)]
pub struct Ticket {
    pub epoch: [u8; 32],
    pub id: u64,
}
#[derive(Clone, Copy)]
pub struct Channel {
    pub epoch: [u8; 32],
    session: u64,
    features: u64,
}
impl Channel {
    pub(crate) fn resume(session: u64, epoch: [u8; 32]) -> Self {
        Self {
            epoch,
            session,
            features: 0,
        }
    }
    pub fn negotiate(client: &mut Client) -> rt::Result<Self> {
        let q = w::frame(client.session, &[0; 32], 0, w::HELLO);
        let r = exchange(client, &q)?;
        let epoch: [u8; 32] = r[40..72].try_into().unwrap();
        if epoch[..16] == [0; 16] {
            return Err(rt::REFUSED);
        }
        Ok(Self {
            epoch,
            session: client.session,
            features: w::word(&r, 32),
        })
    }
    pub fn id_new(&self, c: &mut Client) -> rt::Result<Ticket> {
        let r = self.call(c, 0, w::ID_NEW, 0, 0, &[])?;
        let id = w::word(&r, 16);
        if id == 0 {
            return Err(rt::BAD_ARGUMENT);
        }
        Ok(Ticket {
            epoch: self.epoch,
            id,
        })
    }
    pub fn call(
        &self,
        c: &mut Client,
        id: u64,
        op: u8,
        a: u64,
        b: u64,
        bytes: &[u8],
    ) -> rt::Result<w::Frame> {
        if c.session != self.session {
            return Err(rt::DENIED);
        }
        let mut q = w::frame(self.session, &self.epoch, id, op);
        w::set(&mut q, 24, a);
        w::set(&mut q, 32, b);
        if !w::put(&mut q, bytes) {
            return Err(rt::LIMIT);
        }
        let r = exchange(c, &q)?;
        if r[40..72] != self.epoch || (op != w::ID_NEW && w::word(&r, 16) != id) {
            return Err(w::HISTORY.into());
        }
        Ok(r)
    }
    /// Copy a checked byte range in the same reserved transaction. The source
    /// handle requires READ and its own claim; the destination requires WRITE/X.
    pub fn write_from(
        &self,
        c: &mut Client,
        t: &Ticket,
        ordinal: u64,
        dst: u64,
        src: u64,
        source_at: u64,
        dest_at: u64,
        len: u64,
    ) -> rt::Result<()> {
        if self.features & w::FEATURE_WRITE_FROM == 0 {
            return Err(w::UNSUPPORTED.into());
        }
        if t.epoch != self.epoch {
            return Err(w::HISTORY.into());
        }
        let mut body = [0; 32];
        for (field, n) in body.chunks_exact_mut(8).zip([src, source_at, dest_at, len]) {
            field.copy_from_slice(&n.to_le_bytes());
        }
        self.call(c, t.id, w::WRITE_FROM, ordinal, dst, &body)
            .map(|_| ())
    }
    /// Submit without waiting for the answer. Only QUERY can establish the outcome.
    pub fn submit_commit(&self, c: &mut Client, t: &Ticket) -> rt::Result<()> {
        self.submit_phase(c, t, w::COMMIT)
    }
    pub fn submit_phase(&self, c: &mut Client, t: &Ticket, phase: u8) -> rt::Result<()> {
        if !matches!(phase, w::PREPARE | w::COMMIT) {
            return Err(w::INVALID.into());
        }
        if c.session != self.session || t.epoch != self.epoch {
            return Err(rt::DENIED);
        }
        let q = w::frame(self.session, &self.epoch, t.id, phase);
        send(c, &q).map(|_| ())
    }
    /// Discard already queued answers to known older requests on this dedicated pair.
    pub fn reconcile(&self, c: &mut Client, t: &Ticket) -> rt::Result<(usize, w::Frame)> {
        if c.session != self.session || t.epoch != self.epoch {
            return Err(w::HISTORY.into());
        }
        let mut discarded = 0;
        loop {
            match rt::receive_for(c.rx, 0) {
                Ok(r)
                    if r.kind == 1
                        && r.len == 128
                        && r.tag <= c.tag
                        && r.payload[..2] == [2, w::OP]
                        && r.payload[6] == w::VERSION
                        && w::word(&r.payload, 8) == self.session
                        && r.payload[40..72] == self.epoch =>
                {
                    discarded += 1;
                }
                Ok(_) => return Err(rt::BAD_ARGUMENT),
                Err(rt::WOULD_BLOCK) => break,
                Err(e) => return Err(e),
            }
        }
        self.query(c, t).map(|r| (discarded, r))
    }
    pub fn query(&self, c: &mut Client, ticket: &Ticket) -> rt::Result<w::Frame> {
        if ticket.epoch != self.epoch {
            return Err(w::HISTORY.into());
        }
        self.call(c, ticket.id, w::QUERY, 0, 0, &[])
    }
}
fn send(c: &mut Client, q: &w::Frame) -> rt::Result<u64> {
    if !c.has_ports() || c.disconnected {
        return Err(rt::CLOSED);
    }
    c.tag = c.tag.checked_add(1).ok_or(rt::LIMIT)?;
    let outstanding = c.tag;
    rt::send_for(c.tx, outstanding, q, 15000).map_err(|e| {
        if q[2] == w::COMMIT {
            u64::from(w::UNCERTAIN)
        } else {
            e
        }
    })?;
    Ok(outstanding)
}
fn exchange(c: &mut Client, q: &w::Frame) -> rt::Result<w::Frame> {
    let outstanding = send(c, q)?;
    let invalid = if q[2] == w::COMMIT {
        u64::from(w::UNCERTAIN)
    } else {
        rt::BAD_ARGUMENT
    };
    // If a reply was lost, QUERY uses a new transport tag on the same endpoint.
    // A late older reply is discarded. Future tags are never accepted.
    loop {
        let r = rt::receive_for(c.rx, 15000).map_err(|e| {
            if q[2] == w::COMMIT {
                u64::from(w::UNCERTAIN)
            } else {
                e
            }
        })?;
        if r.kind != 1 || r.len != 128 || r.tag > outstanding {
            return Err(invalid);
        }
        if r.tag < outstanding {
            continue;
        }
        if q[2] == w::HELLO && r.payload[..2] == q[..2] && r.payload[2] == 0 && r.payload[3] != 0 {
            return Err(w::UNSUPPORTED.into());
        }
        if r.payload[..3] != q[..3]
            || r.payload[6] != w::VERSION
            || w::word(&r.payload, 8) != c.session
        {
            return Err(invalid);
        }
        if q[2] != w::HELLO && q[40..72] != r.payload[40..72] {
            return Err(w::HISTORY.into());
        }
        if q[2] != w::ID_NEW && w::word(&r.payload, 16) != w::word(q, 16) {
            return Err(invalid);
        }
        if r.payload[3] != 0 {
            return Err(r.payload[3].into());
        }
        if w::body(&r.payload).is_none() {
            return Err(invalid);
        }
        return Ok(r.payload);
    }
}
