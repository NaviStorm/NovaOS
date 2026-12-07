// SPDX-License-Identifier: MIT
//! Read-only file-service counters for the single-client T5 transaction workload.
use crate::{runtime, tx_wire as w};

#[derive(Default)]
pub struct Window {
    owner: u64,
    id: u64,
    calls: u64,
    pages: [u64; 4],
    first_commit: bool,
    individual: [u64; 4],
}

impl Window {
    /// Count only successful requests belonging to this ticket, including its
    /// exact replayed WRITE_FROM. Do not charge unrelated principals to it.
    pub fn record(&mut self, owner: u64, request: &w::Frame, reply: &w::Frame, before: [u64;4], after: [u64;4]) {
        if reply[3] != 0 { return; }
        if request[2] == w::ID_NEW {
            *self = Self { owner, id: w::word(reply,16), ..Self::default() };
        }
        if self.id == 0 || owner != self.owner || w::word(reply,16) != self.id || self.first_commit {
            return;
        }
        self.calls += 1;
        for i in 0..4 { self.pages[i] += after[i] - before[i]; }
        if request[2] == w::WRITE_FROM { self.individual[0] += after[3] - before[3]; }
        if request[2] == w::PREPARE { self.individual[1] += after[3] - before[3]; }
        if request[2] == w::COMMIT {
            self.first_commit = true;
            self.individual[2] = after[3] - before[3];
            if self.individual[0] > 0 {
                self.individual[3] = self.pages[3] - self.individual[..3].iter().sum::<u64>();
                let text = alloc::format!("T5 window calls={} io={:?} phases={:?}",self.calls,self.pages,self.individual);
                let _ = runtime::call(runtime::DEBUG_WRITE,text.as_ptr() as u64,text.len() as u64,0);
            }
        }
    }
}
