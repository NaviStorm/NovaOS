// SPDX-License-Identifier: MIT
//! Endpoint adapter. Actor identity is taken from the server-owned channel slot.
use super::*;
use crate::{
    transactions::{Authority, Cap, Limits},
    tx_wire as tx,
};

// The life capability is a descendant of the holder's launch grant (SEND), or
// a RECEIVE view on its private life endpoint. Neither check consumes a message.
pub(super) fn live_owner(key: u64) -> rt::Result<()> {
    if key == 0 {
        return Err(w::UNSUPPORTED);
    }
    for right in [rt::RECEIVE, rt::SEND] {
        match rt::value(rt::call(rt::IPC_FEATURES, key, u64::from(right), 1)) {
            Ok(_) => return Ok(()),
            Err(rt::DENIED | rt::REVOKED | rt::CLOSED) => (),
            Err(e) => return Err(e),
        }
    }
    Err(rt::REVOKED)
}
#[derive(Default)]
pub(super) struct Transactions {
    #[cfg(feature = "t5-cost")]
    cost: crate::cost_probe::Window,
    arb: Option<Authority>,
    pressure: Option<(u64, u64)>,
}
impl Transactions {
    pub fn pending(&self) -> bool {
        self.pressure.is_some() || self.arb.as_ref().is_some_and(Authority::pending)
    }
    pub fn watching(&self) -> bool {
        self.arb.as_ref().is_some_and(Authority::watching)
    }
    pub fn advance(&mut self) {
        if let Some(a) = &mut self.arb {
            a.advance()
        }
    }
    pub fn legacy(&mut self, active: bool) {
        if !active
            || self
                .pressure
                .is_some_and(|(o, id)| self.arb.as_ref().is_none_or(|a| !a.declaring(o, id)))
        {
            self.pressure = None;
        }
        if let Some(a) = &mut self.arb {
            a.set_legacy(active)
        }
    }
    pub fn draining(&self) -> bool {
        self.pressure.is_some() || self.arb.as_ref().is_some_and(Authority::draining)
    }
    pub fn closed(&mut self, id: u64) {
        if let Some(a) = &mut self.arb {
            a.forget_closed(id)
        }
    }
}
impl Pending {
    pub(super) fn owned_by(&self, client: &Client) -> bool {
        self.holder == (client.id, client.scoped, client.private_root)
    }
    pub(super) fn permits(&self, c: &Client, q: &Frame) -> bool {
        self.owned_by(c)
            && self.file == w::word(q, 16)
            && matches!(
                (q[1], q[2]),
                (w::WRITE, w::CONTINUE) | (w::SYNC, 0) | (w::CLOSE, w::DISCARD)
            )
    }
    pub(super) fn expire(slot: &mut Option<Self>, client: &mut Client) {
        let Some(p) = slot.as_mut().filter(|p| p.owned_by(client)) else {
            return;
        };
        p.grace = p.grace.saturating_sub(1);
        if p.grace == 0 {
            // Expiry revokes the staging handle. A later SYNC on it must fail.
            client.handles.retain(|h| h.key != p.file);
            *slot = None;
        }
    }
}
impl Client {
    pub(super) fn pins(&self, id: u64) -> bool {
        self.mounted
            && !self.closed
            && (self.cwd.0 == id
                || self.handles.iter().any(|h| h.id == id)
                || self.targets.iter().any(|t| t.id == id)
                || self.copy.as_ref().is_some_and(|c| c.0 == id || c.2 == id))
    }
}
impl Session<'_, '_> {
    pub(super) fn legacy_reply_blocked(&self, c: &Client, q: &Frame) -> bool {
        self.tx.pending()
            && !(self.tx.draining() && self.pending.as_ref().is_some_and(|p| p.permits(c, q)))
    }
    pub(super) fn transaction(
        &mut self,
        c: &mut Client,
        other: Option<&Client>,
        grant: Option<&delegated::Grant>,
        q: &Frame,
        out: &mut Frame,
    ) -> rt::Result<()> {
        if !c.mounted || c.closed || c.scoped || c.private_root.is_some() || w::word(q, 8) != c.id {
            return Err(rt::DENIED);
        }
        // Only a lane with an independently revocable owner can negotiate T3.
        live_owner(rt::config(8 + (c.id >> 63) as usize))?;
        if !self.writable {
            return Err(w::UNSUPPORTED);
        }
        if q[2] == tx::HELLO && self.failed.is_some() {
            return Err(w::UNCERTAIN);
        }
        if q[2] == tx::HELLO && self.tx.arb.is_none() {
            let mut epoch = [0; 32];
            let written = rt::value(rt::call(
                crate::instances::INFO,
                2,
                epoch.as_mut_ptr() as u64,
                32,
            ))?;
            shape(written == 32)?;
            self.tx.arb = Some(Authority::new(epoch, Limits::default()).map_err(u64::from)?);
        }
        if q[2] != tx::HELLO && !c.tx_negotiated {
            return Err(w::UNSUPPORTED);
        }
        if self.failed.is_some() {
            self.tx.arb.as_mut().ok_or(w::UNCERTAIN)?.quarantine();
        }
        self.tx
            .legacy(self.pending.is_some() || self.temporary.any_pending());
        let fs = self.fs.as_mut().ok_or(rt::CLOSED)?;
        let arb = self.tx.arb.as_mut().ok_or(w::UNSUPPORTED)?;
        let cap = |key| {
            c.handle(key).ok().map(|h| Cap {
                id: h.id,
                directory: h.kind == Kind::Directory,
                rights: h.rights,
            })
        };
        if arb.valid_declaration(c.id, q, fs.receipt(), &cap)
            && (self
                .pending
                .as_ref()
                .is_some_and(|p| p.owned_by(c) || p.holder.1)
                || self.temporary.any_pending())
        {
            // A scoped/private uploader may belong to this principal. Never enqueue a
            // client behind its own legacy work. Its SYNC or explicit DISCARD can proceed.
            self.tx.pressure = Some((c.id, tx::word(q, 16)));
            return Err(w::BUSY);
        }
        #[cfg(feature = "transactions-t3-observation")]
        let mut measure = None;
        if q[2] == tx::COMMIT && !arb.frozen() {
            let query = tx::frame(
                c.id,
                q[40..72].try_into().unwrap(),
                tx::word(q, 16),
                tx::QUERY,
            );
            let state = arb.request(fs, c.id, &query, |_| None, |_| false);
            if state[3] == 0 && tx::word(&state, 24) == u64::from(tx::READY) {
                self.clock.sample()?;
                #[cfg(feature = "transactions-t3-observation")]
                {
                    measure = Some(self.dev.counters());
                }
                #[cfg(feature = "transactions-t3-death")]
                if c.id >> 63 == 1 && rt::config(19) == 0x54335055 {
                    crate::publication_witness::arm()
                }
            }
        }
        #[cfg(feature = "transactions-t3-prepare-death")]
        let witness_prepare = q[2] == tx::PREPARE && c.id >> 63 == 1;
        #[cfg(feature = "transactions-t3-prepare-death")]
        if witness_prepare {
            fs.set_cache_budget(0).map_err(|_| rt::BAD_ARGUMENT)?;
            crate::publication_witness::arm_prepare();
        }
        let pinned = |id| {
            c.pins(id) || other.is_some_and(|cl| cl.pins(id)) || grant.is_some_and(|g| g.pins(id))
        };
        #[cfg(feature = "t5-cost")]
        let start_io = self.dev.counters();
        *out = arb.request(fs, c.id, q, cap, pinned);
        #[cfg(feature = "t5-cost")]
        self.tx.cost.record(c.id, q, out, start_io, self.dev.counters());
        #[cfg(feature = "transactions-t3-prepare-death")]
        if witness_prepare {
            crate::publication_witness::end_prepare();
        }
        #[cfg(feature = "transactions-t3-observation")]
        if let Some(before) = measure {
            let after = self.dev.counters();
            let [read, write, flush, ipc]: [u64; 4] =
                core::array::from_fn(|i| after[i] - before[i]);
            #[cfg(feature = "t4-flight")]
            if out[3] != 0 {
                let query = tx::frame(c.id, q[40..72].try_into().unwrap(), tx::word(q,16), tx::QUERY);
                let decision = arb.request(fs, c.id, &query, |_| None, |_| false);
                let msg = alloc::format!("T4 ledger commit_error={} query_error={} state={}",
                    out[3], decision[3], tx::word(&decision,24));
                rt::call(rt::DEBUG_WRITE, msg.as_ptr() as u64, msg.len() as u64, 0);
            }
            let text = alloc::format!(
                "T3 COMMIT status={} read_blocks={} written_blocks={} flush={} block_ipc={}",
                out[3],
                read,
                write,
                flush,
                ipc
            );
            rt::call(rt::DEBUG_WRITE, text.as_ptr() as u64, text.len() as u64, 0);
        }
        if out[3] == 0 && q[2] == tx::HELLO {
            c.tx_negotiated = true
        }
        if arb.frozen() {
            self.failed.get_or_insert(w::UNCERTAIN);
        }
        Ok(())
    }
}
