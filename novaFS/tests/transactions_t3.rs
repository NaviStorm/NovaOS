// SPDX-License-Identifier: MPL-2.0
//! The very same user-space arbiter and wire decoder as the guest, over disposable P9.
#![cfg(feature = "experimental-transactions")]
extern crate alloc;
#[path = "../../novaOS/user/novafs/transactions.rs"]
mod transactions;
#[allow(dead_code)]
#[path = "../../novaOS/abi/file_tx.rs"]
mod tx_wire;
use novafs::device::{Event, Persistence, SimControl, SimDevice, SimFault};
use novafs::time::{Atime, Clock, Timestamp};
use novafs::{Engine, Ids, Mode};
use std::{collections::BTreeMap, sync::Arc};
use transactions::{Authority, Cap, Limits};
use tx_wire as w;

#[cfg(target_os = "macos")]
#[path = "transactions_t3/measure.rs"]
mod measure;
const IDS: Ids = Ids {
    fs: [1; 16],
    lv: [2; 16],
};
const EPOCH: [u8; 32] = [7; 32];
struct Fixed;
impl Clock for Fixed {
    fn now(&self) -> Timestamp {
        Timestamp::utc(123456, 0).unwrap()
    }
}
struct Lab {
    a: Authority,
    fs: Engine<SimDevice>,
    ctl: SimControl,
    caps: BTreeMap<(u64, u64), Cap>,
    pinned: Vec<u64>,
}
impl Lab {
    fn new(sector: u32, limits: Limits) -> Self {
        let d = SimDevice::new(384, sector).unwrap();
        let ctl = d.control();
        let mut fs = Engine::format_p9(d, IDS, Atime::No, Some(Arc::new(Fixed))).unwrap();
        fs.mkdir("/dir").unwrap();
        for n in ["/a", "/b", "/dir/n"] {
            fs.create(n).unwrap();
            fs.write(n, 0, b"old").unwrap();
        }
        let mut caps = BTreeMap::new();
        for owner in 1..=16 {
            for (key, path, dir) in [
                (1, "/a", false),
                (2, "/b", false),
                (3, "/dir/n", false),
                (4, "/dir", true),
                (5, "/", true),
                (6, "/dir/./n", false),
            ] {
                caps.insert(
                    (owner, key),
                    Cap {
                        id: fs.stat(path).unwrap().id,
                        rights: if dir { 127 } else { 3 },
                        directory: dir,
                    },
                );
            }
        }
        ctl.trace(None, None);
        Self {
            a: Authority::new(EPOCH, limits).unwrap(),
            fs,
            ctl,
            caps,
            pinned: vec![],
        }
    }
    fn raw(&mut self, owner: u64, q: &w::Frame) -> w::Frame {
        let caps = &self.caps;
        let pinned = &self.pinned;
        self.a.request(
            &mut self.fs,
            owner,
            q,
            |k| caps.get(&(owner, k)).copied(),
            |v| pinned.contains(&v),
        )
    }
    fn call(&mut self, owner: u64, id: u64, op: u8, a: u64, b: u64, body: &[u8]) -> w::Frame {
        let mut q = w::frame(owner, &EPOCH, id, op);
        w::set(&mut q, 24, a);
        w::set(&mut q, 32, b);
        assert!(w::put(&mut q, body));
        self.raw(owner, &q)
    }
    fn ok(&mut self, o: u64, id: u64, op: u8, a: u64, b: u64, body: &[u8]) -> w::Frame {
        let r = self.call(o, id, op, a, b, body);
        assert_eq!(r[3], 0, "owner={o} id={id} op={op}");
        r
    }
    fn begin(&mut self, o: u64, claims: &[(u64, u64)]) -> u64 {
        let id = w::word(&self.ok(o, 0, w::ID_NEW, 0, 0, &[]), 16);
        self.ok(o, id, w::BEGIN, 0, 0, &[]);
        for &(key, flags) in claims {
            self.ok(o, id, w::DECLARE, key, flags, &[]);
        }
        id
    }
    fn phase(&mut self, o: u64, id: u64, op: u8) -> u8 {
        w::word(&self.ok(o, id, op, 0, 0, &[]), 24) as u8
    }
    fn write(&mut self, o: u64, id: u64, seq: u64, key: u64, value: &[u8]) -> w::Frame {
        let mut body = vec![0; 8];
        body.extend_from_slice(value);
        self.call(o, id, w::WRITE, seq, key, &body)
    }
    fn published(&self, path: &str) -> Vec<u8> {
        let fs = Engine::mount_current(self.ctl.snapshot().device(), IDS, Mode::ReadOnly).unwrap();
        fs.verify().unwrap();
        fs.inspect_id(fs.stat(path).unwrap().id, 0, 64).unwrap()
    }
}
#[test]
fn atomic_queue_fifo_and_reordered_aliases() {
    let mut l = Lab::new(512, Limits::default());
    let p = l.begin(1, &[(1, 0), (6, 0)]);
    assert_eq!(l.phase(1, p, w::RESERVE), w::ACTIVE);
    let q = l.begin(2, &[(3, 0)]);
    assert_eq!(l.phase(2, q, w::RESERVE), w::ACTIVE);
    let x = l.begin(3, &[(3, 1), (2, 1)]);
    assert_eq!(l.phase(3, x, w::RESERVE), w::WAITING);
    let y = l.begin(4, &[(2, 0)]);
    assert_eq!(l.phase(4, y, w::RESERVE), w::WAITING);
    let initial = l.a.wait_edges();
    assert_eq!(initial, vec![(3, 1), (3, 2), (4, 3)]);
    assert!(l.a.pending());
    assert_eq!(l.phase(1, p, w::ABORT), w::ABORTED);
    assert_eq!(l.phase(3, x, w::QUERY), w::WAITING);
    l.a.forget_closed(2);
    assert_eq!(l.phase(3, x, w::QUERY), w::ACTIVE);
    assert_eq!(l.phase(4, y, w::QUERY), w::WAITING);
    let after = l.a.wait_edges();
    assert_eq!(after, vec![(4, 3)]);
    // An attempted expansion drops all holdings and admits the next contender.
    assert_eq!(l.call(3, x, w::DECLARE, 1, 1, &[])[3], w::REPLAN);
    assert_eq!(l.phase(3, x, w::QUERY), w::ABORTED);
    assert_eq!(l.phase(4, y, w::QUERY), w::ACTIVE);
    println!(
        "T3_GRAPH {}",
        serde_json::json!({"schedule":["S1(a,n)","S2(n)","X3(n,b)","S4(b)"],"edges":initial,"after_close_2":after})
    );
}
#[test]
fn reads_writes_lost_reply_and_no_republication() {
    for s in [512, 4096] {
        let mut l = Lab::new(s, Limits::default());
        let base = l.fs.receipt();
        let id = l.begin(1, &[(1, 1), (2, 1)]);
        l.phase(1, id, w::RESERVE);
        assert_eq!(l.write(1, id, 1, 1, b"ABC")[3], 0);
        assert_eq!(l.write(1, id, 1, 1, b"ABC")[3], 0);
        assert_eq!(l.write(1, id, 2, 2, b"DEF")[3], 0);
        let mut req = [0; 9];
        req[8] = 3;
        assert_eq!(
            w::body(&l.ok(1, id, w::READ, 3, 1, &req)),
            Some(&b"ABC"[..])
        );
        l.phase(1, id, w::PREPARE);
        assert_eq!(l.published("/a"), b"old");
        assert_eq!(l.published("/b"), b"old");
        l.ctl.trace(None, None);
        let lost = l.ok(1, id, w::COMMIT, 0, 0, &[]);
        let io = l.ctl.events();
        assert_eq!(w::word(&lost, 32), base.birth + 1);
        assert_eq!(
            io.iter()
                .filter(|v| matches!(v, Event::FlushCompleted(_)))
                .count(),
            2
        );
        assert_eq!(
            io.iter()
                .filter(|v| matches!(v, Event::WriteSubmitted(0 | 1)))
                .count(),
            1
        );
        let again = l.ok(1, id, w::COMMIT, 0, 0, &[]);
        let q = l.ok(1, id, w::QUERY, 0, 0, &[]);
        assert_eq!(w::body(&q), w::body(&lost));
        assert_eq!(w::body(&q), w::body(&again));
        assert_eq!(l.ctl.events(), io);
        assert_eq!(l.published("/a"), b"ABC");
        assert_eq!(l.published("/b"), b"DEF");
        assert_eq!(l.call(2, id, w::QUERY, 0, 0, &[])[3], w::HISTORY);
        assert_eq!(l.call(1, id, w::ACK, 0, 0, b"bad")[3], w::INVALID);
        l.ok(1, id, w::ACK, 0, 0, w::body(&q).unwrap());
        assert_eq!(l.call(1, id, w::QUERY, 0, 0, &[])[3], w::HISTORY);
        assert!(!l.a.pending());
    }
}
#[test]
fn whole_head_conflict_and_freshness_loss() {
    let mut l = Lab::new(4096, Limits::default());
    let a = l.begin(1, &[(1, 1)]);
    let b = l.begin(2, &[(2, 1)]);
    for (o, id, key) in [(1, a, 1), (2, b, 2)] {
        assert_eq!(l.phase(o, id, w::RESERVE), w::ACTIVE);
        assert_eq!(l.write(o, id, 1, key, b"new")[3], 0);
        l.phase(o, id, w::PREPARE);
    }
    l.phase(1, a, w::COMMIT);
    assert_eq!(l.call(2, b, w::COMMIT, 0, 0, &[])[3], w::STALE);
    assert_eq!(l.phase(2, b, w::QUERY), w::CONFLICT);
    assert_eq!(l.published("/b"), b"old");
    l.a = Authority::new([8; 32], Limits::default()).unwrap();
    assert_eq!(l.call(1, a, w::QUERY, 0, 0, &[])[3], w::HISTORY);
}
#[test]
fn subtree_rename_receipts_held_handles_and_revoked_rights() {
    let mut l = Lab::new(512, Limits::default());
    let p = l.begin(1, &[(4, 3)]);
    assert_eq!(l.phase(1, p, w::RESERVE), w::ACTIVE);
    let block = l.begin(2, &[(6, 1)]);
    assert_eq!(l.phase(2, block, w::RESERVE), w::WAITING);
    let actual = l.fs.stat("/dir/n").unwrap().id;
    l.pinned.push(actual);
    assert_eq!(l.call(1, p, w::REMOVE_FILE, 1, 4, b"n")[3], w::REPLAN);
    assert_eq!(l.phase(1, p, w::QUERY), w::ABORTED);
    assert_eq!(l.phase(2, block, w::QUERY), w::ACTIVE);
    assert_eq!(l.published("/dir/n"), b"old");
    l.phase(2, block, w::ABORT);
    let p = l.begin(1, &[(4, 3)]);
    assert_eq!(l.phase(1, p, w::RESERVE), w::ACTIVE);
    let block = l.begin(2, &[(6, 1)]);
    assert_eq!(l.phase(2, block, w::RESERVE), w::WAITING);
    let mut rename = 4u64.to_le_bytes().to_vec();
    rename.extend_from_slice(&[1, b'n', b'z']);
    l.ok(1, p, w::RENAME_FREE, 1, 4, &rename);
    assert_eq!(l.write(1, p, 2, 6, b"new")[3], 0);
    l.phase(1, p, w::PREPARE);
    l.phase(1, p, w::COMMIT);
    assert_eq!(l.fs.stat("/dir/z").unwrap().id, actual);
    assert_eq!(l.published("/dir/z"), b"new");
    assert_eq!(l.call(2, block, w::PREPARE, 0, 0, &[])[3], w::STALE);
    let id = l.begin(3, &[(3, 1)]);
    l.phase(3, id, w::RESERVE);
    assert_eq!(l.write(3, id, 1, 3, b"bad")[3], 0);
    l.phase(3, id, w::PREPARE);
    l.caps.get_mut(&(3, 3)).unwrap().rights = 1;
    assert_eq!(l.call(3, id, w::COMMIT, 0, 0, &[])[3], w::DENIED);
    assert_eq!(l.published("/dir/z"), b"new");
}
#[test]
fn names_predicates_and_rebinding() {
    let mut l = Lab::new(4096, Limits::default());
    let p = l.begin(1, &[(5, 3)]);
    l.phase(1, p, w::RESERVE);
    let x = l.begin(2, &[(4, 2)]);
    assert_eq!(l.phase(2, x, w::RESERVE), w::WAITING);
    let mut rename = 5u64.to_le_bytes().to_vec();
    rename.extend_from_slice(&[3, b'd', b'i', b'r', b'd']);
    l.ok(1, p, w::RENAME_FREE, 1, 5, &rename);
    l.ok(1, p, w::MKDIR, 2, 5, b"dir");
    assert_eq!(l.call(1, p, w::CREATE, 3, 4, b"h")[3], w::REPLAN);
    assert!(l.fs.stat("/dir/n").is_ok());
    assert!(l.fs.stat("/d").is_err());
    assert_eq!(l.phase(2, x, w::QUERY), w::ACTIVE);
}
#[test]
fn sealed_limits_timeouts_and_per_owner_credits() {
    let limits = Limits {
        records: 4,
        claims: 1,
        operations: 1,
        rounds: 5,
    };
    let mut l = Lab::new(512, limits);
    let id = l.begin(1, &[(1, 1)]);
    l.phase(1, id, w::RESERVE);
    let w_id = l.begin(2, &[(1, 1)]);
    assert_eq!(l.phase(2, w_id, w::RESERVE), w::WAITING);
    for _ in 0..5 {
        l.a.advance();
    }
    for (o, i) in [(1, id), (2, w_id)] {
        assert_eq!(l.phase(o, i, w::QUERY), w::ABORTED);
    }
    assert!(!l.a.watching());
    let p = l.begin(1, &[(1, 1)]);
    assert_eq!(l.call(1, p, w::DECLARE, 2, 1, &[])[3], w::LIMIT);
    assert_eq!(l.call(1, 0, w::ID_NEW, 0, 0, &[])[3], w::LIMIT);
    l.ok(1, id, w::ACK, 0, 0, &[]);
    let t = l.begin(1, &[(1, 1)]);
    l.phase(1, t, w::RESERVE);
    assert_eq!(l.write(1, t, 1, 1, b"private")[3], 0);
    assert_eq!(l.write(1, t, 2, 1, b"overflow")[3], w::LIMIT);
    assert_eq!(l.published("/a"), b"old");
}
#[test]
fn forbidden_ticket_malformed_and_fifo_under_load() {
    let mut l = Lab::new(512, Limits::default());
    let mut qs = vec![];
    for o in 1..=16 {
        let t = l.begin(o, &[(1, 1)]);
        assert_eq!(
            l.phase(o, t, w::RESERVE),
            if o == 1 { w::ACTIVE } else { w::WAITING }
        );
        qs.push(t);
    }
    let mut bad = w::frame(1, &EPOCH, qs[0], w::QUERY);
    bad[4] = 57;
    assert_eq!(l.raw(1, &bad)[3], w::INVALID);
    bad[4] = 0;
    assert_eq!(l.raw(2, &bad)[3], w::DENIED);
    for (idx, id) in qs.iter().enumerate() {
        let owner = idx as u64 + 1;
        for (j, other) in qs.iter().enumerate().skip(idx) {
            assert_eq!(
                l.phase(j as u64 + 1, *other, w::QUERY),
                if j == idx { w::ACTIVE } else { w::WAITING }
            );
        }
        l.phase(owner, *id, w::ABORT);
        l.ok(owner, *id, w::ACK, 0, 0, &[]);
    }
    assert!(!l.a.watching());
}
#[test]
fn uncertain_publication_quarantines_all_mutators() {
    for s in [512, 4096] {
        let mut l = Lab::new(s, Limits::default());
        let id = l.begin(1, &[(1, 1)]);
        l.phase(1, id, w::RESERVE);
        l.write(1, id, 1, 1, b"new");
        l.phase(1, id, w::PREPARE);
        l.ctl
            .inject(SimFault::Flush {
                ordinal: 2,
                persist_newest: usize::MAX,
            })
            .unwrap();
        assert_eq!(l.call(1, id, w::COMMIT, 0, 0, &[])[3], w::UNCERTAIN);
        assert!(l.a.frozen() && l.a.pending());
        assert_eq!(l.phase(1, id, w::QUERY), w::UNKNOWN);
        l.a.forget_closed(1);
        assert_eq!(l.phase(1, id, w::QUERY), w::UNKNOWN);
        assert_eq!(l.call(1, id, w::ABORT, 0, 0, &[])[3], w::UNCERTAIN);
        assert_eq!(l.call(2, 0, w::ID_NEW, 0, 0, &[])[3], w::UNCERTAIN);
        l.ctl.power_cut(Persistence::None).unwrap();
        assert_eq!(l.published("/a"), b"new");
    }
}

#[path = "transactions_t3/serial.rs"]
mod serial;
