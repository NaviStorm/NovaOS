// SPDX-License-Identifier: MIT
#![no_std]
use nova_system::{
    Result,
    files::{Session, Ticket, TransactionHandle, transaction_wire as tx},
};

/// The caller owns the ticket before declaring any work. On transport uncertainty,
/// keep this ticket and call reconcile on the same authenticated session.
pub fn stage_pair(
    s: &mut Session,
    id: &Ticket,
    a: &TransactionHandle,
    b: &TransactionHandle,
) -> Result<u64> {
    let mut t = s.transactions()?;
    t.begin(id)?;
    t.declare(id, a, true)?;
    t.declare(id, b, true)?;
    let state = t.reserve(id)?;
    if state == u64::from(tx::ACTIVE) {
        t.write(id, 1, a, 0, b"alpha")?;
        t.write(id, 2, b, 0, b"bravo")?;
        t.prepare(id)?;
    }
    Ok(state)
}
/// Resume an existing WAITING ticket by querying its state. Once ACTIVE, continue
/// with the two writes above. A READY ticket can be submitted or reconciled.
pub fn decision(s: &mut Session, id: &Ticket) -> Result<[u8; 128]> {
    s.transactions()?.reconcile(id)
}
