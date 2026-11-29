// SPDX-License-Identifier: MIT
//! Single-threaded admission for one mounted lineage. Client authority comes from the endpoint.
use crate::tx_wire as w;
use alloc::{string::String, vec::Vec};
use novafs::{BatchObject, BatchOp, BatchTarget, BatchWriter, Device, Engine, Error, Kind, Ref};
use zeroize::Zeroizing;

#[path = "transactions/operations.rs"]
mod operations;
use operations::{Action, Claim};

/// Only the service constructs these, after looking up a live local handle.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Cap {
    pub id: u64,
    pub directory: bool,
    pub rights: u8,
}
/// Administrative quotas on independently retained decisions, declarations and private frames.
#[derive(Clone, Copy)]
pub struct Limits {
    pub records: usize,
    pub claims: usize,
    pub operations: usize,
    pub rounds: u64,
}
impl Default for Limits {
    fn default() -> Self {
        Self {
            records: 16,
            claims: 32,
            operations: 64,
            rounds: 4096,
        }
    }
}
struct Record {
    owner: u64,
    id: u64,
    state: u8,
    deadline: u64,
    closed_until: Option<u64>,
    rank: u64,
    base: Ref,
    receipt: Option<Ref>,
    claims: Vec<Claim>,
    actions: Vec<Action>,
    prepared: Option<novafs::Batch>,
}
impl Record {
    fn finish(&mut self, state: u8) {
        self.state = state;
        self.prepared = None;
        self.actions = Vec::new();
        self.claims = Vec::new();
    }
    fn held(&self) -> bool {
        matches!(self.state, w::ACTIVE | w::READY | w::PUBLISHING)
    }
    fn live(&self) -> bool {
        matches!(
            self.state,
            w::ISSUED | w::DECLARING | w::WAITING | w::ACTIVE | w::READY | w::PUBLISHING
        )
    }
    fn overlap(&self, other: &Self) -> bool {
        self.claims
            .iter()
            .any(|a| other.claims.iter().any(|b| a.conflicts(b)))
    }
}
pub struct Authority {
    epoch: [u8; 32],
    limits: Limits,
    rows: Vec<Record>,
    next: u64,
    rank: u64,
    round: u64,
    frozen: bool,
    legacy: bool,
}
type Result<T> = core::result::Result<T, u8>;
fn engine_error(e: Error) -> u8 {
    match e {
        Error::Publication { .. } | Error::UnknownOutcome => w::UNCERTAIN,
        Error::NotFound => 20,
        Error::Corrupt(_) => 21,
        Error::Io(_) | Error::Unavailable => 26,
        Error::ReadOnly => w::DENIED,
        Error::NoMemory => 13,
        Error::NoSpace | Error::PoolFull | Error::QuotaExceeded | Error::MaintenanceExhausted => 23,
        Error::Exists => 27,
        Error::NotEmpty => 28,
        Error::NotDirectory => 29,
        Error::IsDirectory => 30,
        Error::Limit(_) => w::LIMIT,
        Error::Busy => w::STALE,
        _ => w::INVALID,
    }
}
impl Authority {
    pub fn new(epoch: [u8; 32], limits: Limits) -> Result<Self> {
        if epoch[..16] == [0; 16]
            || epoch[16..24] == [0; 8]
            || epoch[24..] == [0; 8]
            || limits.records == 0
            || limits.rounds == 0
        {
            return Err(w::UNSUPPORTED);
        }
        Ok(Self {
            epoch,
            limits,
            rows: Vec::new(),
            next: 0,
            rank: 0,
            round: 0,
            frozen: false,
            legacy: false,
        })
    }
    pub fn pending(&self) -> bool {
        self.frozen || self.rows.iter().any(|r| r.held() || r.state == w::WAITING)
    }
    pub fn watching(&self) -> bool {
        self.rows.iter().any(|r| r.live() || r.closed_until.is_some())
    }
    pub fn set_legacy(&mut self, active: bool) {
        self.legacy = active;
        if !active {
            self.grant()
        }
    }
    pub fn draining(&self) -> bool {
        self.legacy && !self.frozen && self.rows.iter().any(|r| r.state == w::WAITING)
    }
    pub fn declaring(&self, owner: u64, id: u64) -> bool {
        self.rows
            .iter()
            .any(|r| r.owner == owner && r.id == id && r.state == w::DECLARING)
    }
    /// A malformed or foreign request must never start another uploader's grace period.
    pub fn valid_declaration(
        &self,
        owner: u64,
        q: &w::Frame,
        head: Ref,
        cap: &impl Fn(u64) -> Option<Cap>,
    ) -> bool {
        !self.frozen
            && q[2] == w::RESERVE
            && w::body(q) == Some(&[][..])
            && q[40..72] == self.epoch
            && w::word(q, 8) == owner
            && w::word(q, 24) == 0
            && w::word(q, 32) == 0
            && self.rows.iter().any(|r| {
                r.owner == owner
                    && r.id == w::word(q, 16)
                    && r.state == w::DECLARING
                    && r.base == head
                    && !r.claims.is_empty()
                    && r.validate(cap).is_ok()
            })
    }
    pub fn frozen(&self) -> bool {
        self.frozen
    }
    /// A failed backend forbids further submissions. Retained decisions remain readable.
    pub fn quarantine(&mut self) {
        self.frozen = true;
        for row in &mut self.rows {
            row.prepared = None;
        }
    }
    pub fn revoke(&mut self, owner: u64) {
        // Publication runs to completion on this executor before another callback can run.
        for r in &mut self.rows {
            if r.owner == owner && r.live() && r.state != w::PUBLISHING {
                r.finish(w::ABORTED)
            }
        }
        self.grant();
    }
    pub fn forget_closed(&mut self, owner: u64) {
        self.revoke(owner);
        // The dead endpoint cannot delegate or reacquire its session. Keep the terminal
        // record for one bounded grace interval. Repeated notifications cannot extend it.
        let until = self.round.saturating_add(self.limits.rounds);
        for r in self.rows.iter_mut().filter(|r| r.owner == owner) {
            if !matches!(r.state, w::PUBLISHING | w::UNKNOWN) {
                r.closed_until.get_or_insert(until);
            }
        }
    }
    pub fn advance(&mut self) {
        self.round = self.round.saturating_add(1);
        // An ID without BEGIN has no possible publication and may be forgotten safely.
        self.rows.retain(|r| {
            (r.state != w::ISSUED || r.deadline > self.round)
                && r.closed_until.is_none_or(|until| self.round < until)
        });
        for r in &mut self.rows {
            if r.live() && r.deadline <= self.round && r.state != w::PUBLISHING {
                r.finish(w::ABORTED)
            }
        }
        self.grant();
    }
    /// Snapshot for the independent host oracle. No guest API exposes other actors.
    #[cfg(test)]
    pub fn wait_edges(&self) -> Vec<(u64, u64)> {
        let mut edges = Vec::new();
        for row in self.rows.iter().filter(|r| r.state == w::WAITING) {
            for other in &self.rows {
                if row.id != other.id
                    && (other.held() || other.state == w::WAITING && other.rank < row.rank)
                    && row.overlap(other)
                {
                    edges.push((row.owner, other.owner));
                }
            }
        }
        edges.sort_unstable();
        edges
    }
    fn grant(&mut self) {
        if self.frozen || self.legacy {
            return;
        }
        for i in 0..self.rows.len() {
            let r = &self.rows[i];
            if r.state != w::WAITING {
                continue;
            }
            let blocked = self.rows.iter().any(|p| {
                p.id != r.id
                    && (p.held() || p.state == w::WAITING && p.rank < r.rank)
                    && r.overlap(p)
            });
            if !blocked {
                self.rows[i].state = w::ACTIVE;
                self.rows[i].deadline = self.round.saturating_add(self.limits.rounds);
            }
        }
    }
    fn outcome(&self, i: usize, out: &mut w::Frame) {
        let r = &self.rows[i];
        w::set(out, 16, r.id);
        w::set(out, 24, r.state.into());
        if let Some(head) = r.receipt {
            w::set(out, 32, head.birth);
            w::put(out, &head.to_bytes());
        }
    }
    pub fn request<D: Device>(
        &mut self,
        fs: &mut Engine<D>,
        owner: u64,
        q: &w::Frame,
        cap: impl Fn(u64) -> Option<Cap>,
        pinned: impl Fn(u64) -> bool,
    ) -> w::Frame {
        let mut out = w::frame(owner, &self.epoch, w::word(q, 16), q[2]);
        if let Err(e) = self.execute(fs, owner, q, &mut out, &cap, &pinned) {
            out[3] = e
        }
        out
    }
    fn execute<D: Device>(
        &mut self,
        fs: &mut Engine<D>,
        owner: u64,
        q: &w::Frame,
        out: &mut w::Frame,
        cap: &impl Fn(u64) -> Option<Cap>,
        pinned: &impl Fn(u64) -> bool,
    ) -> Result<()> {
        let body = w::body(q).ok_or(w::INVALID)?;
        let (id, a, b) = (w::word(q, 16), w::word(q, 24), w::word(q, 32));
        if owner == 0 || w::word(q, 8) != owner {
            return Err(w::DENIED);
        }
        let op = q[2];
        if op == w::HELLO {
            if (id, a, b) != (0, 0, 0) || !body.is_empty() || q[40..72] != [0; 32] {
                return Err(w::INVALID);
            }
            if fs.atime_policy().is_none() {
                return Err(w::UNSUPPORTED);
            }
            w::set(out, 32, w::FEATURE_WRITE_FROM);
            return Ok(());
        }
        if q[40..72] != self.epoch {
            return Err(w::HISTORY);
        }
        if op == w::ACK && (a, b) != (0, 0) {
            return Err(w::INVALID);
        }
        if !matches!(
            op,
            w::ACK
                | w::DECLARE
                | w::WRITE
                | w::WRITE_FROM
                | w::READ
                | w::CREATE
                | w::MKDIR
                | w::RENAME_FREE
                | w::REMOVE_FILE
                | w::REMOVE_DIR
        ) && ((a, b) != (0, 0) || !body.is_empty())
        {
            return Err(w::INVALID);
        }
        if self.frozen && !matches!(op, w::QUERY | w::ACK | w::ABORT) {
            // F2 from an earlier transaction survives a *later* storage failure
            // in this incarnation. Re-emit only the authenticated owner's exact
            // terminal receipt. No clock sample, plan or device call is needed.
            if op == w::COMMIT {
                let i = self.rows.iter().position(|r| r.owner == owner && r.id == id)
                    .ok_or(w::HISTORY)?;
                if self.rows[i].state == w::COMMITTED {
                    self.outcome(i, out);
                    return Ok(());
                }
            }
            return Err(w::UNCERTAIN);
        }
        if op == w::ID_NEW {
            if id != 0 {
                return Err(w::INVALID);
            }
            if let Some(i) = self
                .rows
                .iter()
                .position(|r| r.owner == owner && r.state == w::ISSUED)
            {
                self.outcome(i, out);
                return Ok(());
            }
            if self.rows.iter().any(|r| r.owner == owner && r.live()) {
                return Err(w::BUSY);
            }
            if self.rows.iter().filter(|r| r.owner == owner).count()
                >= self.limits.records.div_ceil(2)
                || self.rows.len() >= self.limits.records
            {
                return Err(w::LIMIT);
            }
            let id = self.next.checked_add(1).ok_or(w::LIMIT)?;
            let deadline = self.round.checked_add(self.limits.rounds).ok_or(w::LIMIT)?;
            self.rows.try_reserve(1).map_err(|_| 13u8)?;
            self.rows.push(Record {
                owner,
                id,
                state: w::ISSUED,
                deadline,
                closed_until: None,
                rank: 0,
                base: fs.receipt(),
                receipt: None,
                claims: Vec::new(),
                actions: Vec::new(),
                prepared: None,
            });
            self.next = id;
            self.outcome(self.rows.len() - 1, out);
            return Ok(());
        }
        let i = self
            .rows
            .iter()
            .position(|r| r.id == id && r.owner == owner)
            .ok_or(w::HISTORY)?;
        let state = self.rows[i].state;
        match op {
            w::QUERY => {
                if state == w::WAITING {
                    self.rows[i].deadline = self.round.saturating_add(self.limits.rounds);
                }
            }
            w::ACK if !self.rows[i].live() && state != w::UNKNOWN => {
                let receipt = self.rows[i].receipt.map(|r| r.to_bytes());
                if body != receipt.as_ref().map_or(&[][..], |v| v.as_slice()) {
                    return Err(w::INVALID);
                }
                self.outcome(i, out);
                self.rows.swap_remove(i);
                return Ok(());
            }
            w::ABORT => {
                if state == w::UNKNOWN || state == w::PUBLISHING {
                    return Err(w::UNCERTAIN);
                }
                if self.rows[i].live() {
                    self.rows[i].finish(w::ABORTED);
                    self.grant()
                }
            }
            w::BEGIN if matches!(state, w::ISSUED | w::DECLARING) => {
                self.rows[i].state = w::DECLARING
            }
            w::COMMIT if state == w::COMMITTED => (),
            w::DECLARE if state != w::DECLARING => {
                if matches!(state, w::WAITING | w::ACTIVE | w::READY) {
                    self.rows[i].finish(w::ABORTED);
                    self.grant()
                }
                return Err(w::REPLAN);
            }
            w::RESERVE if matches!(state, w::WAITING | w::ACTIVE | w::READY) => (),
            w::PREPARE if state == w::READY => (),
            w::DECLARE
            | w::RESERVE
            | w::WRITE
            | w::WRITE_FROM
            | w::READ
            | w::CREATE
            | w::MKDIR
            | w::REMOVE_FILE
            | w::REMOVE_DIR
            | w::RENAME_FREE
            | w::PREPARE
            | w::COMMIT => {
                if !self.rows[i].live() {
                    return Err(if state == w::CONFLICT {
                        w::STALE
                    } else {
                        w::INVALID
                    });
                }
                if fs.receipt() != self.rows[i].base {
                    self.rows[i].finish(w::CONFLICT);
                    self.grant();
                    return Err(w::STALE);
                }
                let result = self.operate(fs, i, q, body, out, cap, pinned);
                if let Err(e) = result {
                    if e == w::UNCERTAIN {
                        self.frozen = true;
                        self.rows[i].finish(w::UNKNOWN)
                    } else if e != w::BUSY {
                        self.rows[i].finish(w::ABORTED);
                        if matches!(e, 21 | 26) {
                            self.frozen = true
                        }
                    }
                    self.grant();
                    return Err(e);
                }
            }
            _ => return Err(w::INVALID),
        }
        self.outcome(i, out);
        Ok(())
    }
    fn operate<D: Device>(
        &mut self,
        fs: &mut Engine<D>,
        i: usize,
        q: &w::Frame,
        body: &[u8],
        out: &mut w::Frame,
        cap: &impl Fn(u64) -> Option<Cap>,
        pinned: &impl Fn(u64) -> bool,
    ) -> Result<()> {
        let large = q[2] == w::WRITE_FROM
            || self.rows[i]
                .actions
                .iter()
                .any(|a| a.request[2] == w::WRITE_FROM);
        if large && !matches!(q[2], w::COMMIT | w::RESERVE | w::DECLARE) {
            // One retained large plan per authority. Eviction releases only
            // rebuildable staging, leaving claims and confirmed decisions intact.
            for (index, row) in self.rows.iter_mut().enumerate() {
                if index != i {
                    row.prepared = None;
                }
            }
        }
        let r = &mut self.rows[i];
        let (a, b) = (w::word(q, 24), w::word(q, 32));
        match q[2] {
            w::DECLARE => {
                if !body.is_empty() || a == 0 || b > 3 {
                    return Err(w::INVALID);
                }
                let claim = Claim::new(fs, a, cap(a).ok_or(w::DENIED)?, b as u8)?;
                if r.claims.iter().any(|c| c.same(&claim)) {
                    return Ok(());
                }
                if r.claims.len() >= self.limits.claims {
                    return Err(w::LIMIT);
                }
                r.claims.try_reserve(1).map_err(|_| 13u8)?;
                r.claims.push(claim)
            }
            w::RESERVE if r.state == w::DECLARING => {
                r.validate(cap)?;
                if r.claims.is_empty() {
                    return Err(w::INVALID);
                }
                self.rank = self.rank.checked_add(1).ok_or(w::LIMIT)?;
                r.rank = self.rank;
                r.state = w::WAITING;
                self.grant()
            }
            w::PREPARE | w::COMMIT if matches!(r.state, w::ACTIVE | w::READY) => {
                if q[2] == w::COMMIT && r.state != w::READY {
                    return Err(w::INVALID);
                }
                r.validate(cap)?;
                for a in &r.actions {
                    a.check_removal(fs, pinned)?
                }
                let mut plan = if let Some(plan) = r.prepared.take() {
                    plan
                } else {
                    let writer = BatchWriter::new(fs).map_err(engine_error)?;
                    let objects = r.objects(&writer)?;
                    let ops = r.program(&objects)?;
                    writer
                        .prepare(&writer.base(), &[], &ops)
                        .map_err(engine_error)?
                };
                if q[2] == w::PREPARE {
                    if large {
                        r.prepared = Some(plan);
                    }
                    r.state = w::READY
                } else {
                    #[cfg(target_os = "none")]
                    #[cfg(feature = "t5-cut")]
                    if plan.cost().data_blocks >= 1024 {
                        crate::cut_probe::arm(fs).map_err(engine_error)?;
                    }
                    r.state = w::PUBLISHING;
                    let receipt = plan.publish_on(fs).map_err(engine_error)?;
                    r.receipt = Some(receipt);
                    r.finish(w::COMMITTED);
                    self.grant()
                }
            }
            w::WRITE
            | w::WRITE_FROM
            | w::READ
            | w::CREATE
            | w::MKDIR
            | w::REMOVE_FILE
            | w::REMOVE_DIR
            | w::RENAME_FREE
                if r.state == w::ACTIVE =>
            {
                if a == 0 {
                    return Err(w::INVALID);
                }
                r.validate(cap)?;
                for a in &r.actions {
                    a.check_removal(fs, pinned)?
                }
                if let Some(old) = r
                    .actions
                    .iter()
                    .find(|action| w::word(&action.request, 24) == a)
                {
                    if *old.request != *q {
                        return Err(w::INVALID);
                    }
                    w::put(out, &old.answer);
                    return Ok(());
                }
                if r.actions.len() >= self.limits.operations {
                    return Err(w::LIMIT);
                }
                if a != r.actions.len() as u64 + 1 {
                    return Err(w::INVALID);
                }
                let action = Action::new(fs, q, b, body, cap, &r.claims)?;
                action.check_removal(fs, pinned)?;
                if r.actions.iter().any(|old| action.parent_moved_by(old)) {
                    return Err(w::REPLAN);
                }
                r.actions.try_reserve(1).map_err(|_| 13u8)?;
                r.prepared = None;
                r.actions.push(action);
                let writer = BatchWriter::new(fs).map_err(engine_error)?;
                let objects = r.objects(&writer)?;
                let ops = r.program(&objects)?;
                let plan = writer
                    .prepare(&writer.base(), &[], &ops)
                    .map_err(engine_error)?;
                if q[2] == w::READ {
                    let n = r.actions.iter().filter(|x| x.request[2] == w::READ).count() - 1;
                    let bytes = plan.inspection(n).ok_or(w::INVALID)?;
                    let answer = &mut r.actions.last_mut().unwrap().answer;
                    answer.try_reserve_exact(bytes.len()).map_err(|_| 13u8)?;
                    answer.extend_from_slice(bytes);
                    w::put(out, bytes);
                }
                if large {
                    r.prepared = Some(plan);
                }
            }
            _ => {
                return Err(if r.state == w::WAITING {
                    w::BUSY
                } else {
                    w::INVALID
                });
            }
        }
        Ok(())
    }
}
impl Record {
    fn validate(&self, cap: &impl Fn(u64) -> Option<Cap>) -> Result<()> {
        if self.claims.iter().all(|c| cap(c.key) == Some(c.cap))
            && self.actions.iter().all(|a| a.authorized(cap))
        {
            Ok(())
        } else {
            Err(w::DENIED)
        }
    }
    fn objects<D: Device>(
        &self,
        w: &BatchWriter<D>,
    ) -> Result<Vec<(Option<BatchObject>, Option<BatchObject>)>> {
        let mut objects = Vec::new();
        objects
            .try_reserve_exact(self.actions.len())
            .map_err(|_| 13u8)?;
        for a in &self.actions {
            objects.push((a.object(w)?, a.source(w)?))
        }
        Ok(objects)
    }
    fn program<'a>(
        &'a self,
        objects: &'a [(Option<BatchObject>, Option<BatchObject>)],
    ) -> Result<Vec<BatchOp<'a>>> {
        let mut ops = Vec::new();
        ops.try_reserve_exact(self.actions.len())
            .map_err(|_| 13u8)?;
        for (a, o) in self.actions.iter().zip(objects) {
            ops.push(a.op(o.0.as_ref(), o.1.as_ref())?)
        }
        Ok(ops)
    }
}
