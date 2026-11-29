// SPDX-License-Identifier: MPL-2.0
//! Recovery tests at the user-space transaction boundary, on disposable P9 media.
#![cfg(feature = "experimental-transactions")]
extern crate alloc;
#[path = "../../novaOS/user/novafs/transactions.rs"]
mod transactions;
#[allow(dead_code)]
#[path = "../../novaOS/abi/file_tx.rs"]
mod tx_wire;
use novafs::device::{Event, Persistence, SimControl, SimDevice, SimFault, SimSnapshot};
use novafs::time::{Atime, Clock, Times, Timestamp};
use novafs::{check_image, Device, Engine, Error, Ids, Mode, PairStatus, Stat, VolumeAccounting};
use std::{collections::BTreeMap, path::PathBuf, sync::Arc};
use transactions::{Authority, Cap, Limits};
use tx_wire as w;
include!("common/transaction_lab.rs");

fn evidence(name: &str, data: &[u8]) {
    if let Some(root) = std::env::var_os("T4_EVIDENCE") {
        let dir = PathBuf::from(root);
        std::fs::create_dir_all(&dir).unwrap();
        std::fs::write(dir.join(name), data).unwrap();
    }
}

fn ready(l: &mut Lab, owner: u64) -> u64 {
    ready_with(l, owner, b"alpha", b"bravo")
}

fn ready_with(l: &mut Lab, owner: u64, first: &[u8], second: &[u8]) -> u64 {
    let id = l.begin(owner, &[(1, 1), (2, 1)]);
    assert_eq!(l.phase(owner, id, w::RESERVE), w::ACTIVE);
    assert_eq!(l.write(owner, id, 1, 1, first)[3], 0);
    assert_eq!(l.write(owner, id, 2, 2, second)[3], 0);
    assert_eq!(l.phase(owner, id, w::PREPARE), w::READY);
    id
}

#[test]
fn retained_proof_survives_later_failure_and_exact_replay_is_io_free() {
    for sector in [512, 4096] {
        let mut l = Lab::new(sector, Limits { rounds: 5, ..Limits::default() });
        let a = ready(&mut l, 1);
        let lost = l.ok(1, a, w::COMMIT, 0, 0, &[]);
        let b = ready_with(&mut l, 2, b"other", b"later");
        l.ctl.trace(None, None);
        l.ctl.inject(SimFault::Flush { ordinal: 2, persist_newest: 1 }).unwrap();
        assert_eq!(l.call(2, b, w::COMMIT, 0, 0, &[])[3], w::UNCERTAIN);
        let io = l.ctl.events();
        assert_eq!(l.ok(1, a, w::COMMIT, 0, 0, &[]), lost);
        assert_eq!(l.phase(1, a, w::QUERY), w::COMMITTED);
        assert_eq!(l.call(1, a, w::COMMIT, 1, 0, &[])[3], w::INVALID);
        assert_eq!(l.call(1, a, w::COMMIT, 0, 0, b"x")[3], w::INVALID);
        assert_eq!(l.call(2, a, w::COMMIT, 0, 0, &[])[3], w::HISTORY);
        assert_eq!(l.call(2, b, w::ACK, 0, 0, w::body(&lost).unwrap())[3], w::INVALID);
        assert_eq!(l.call(1, a, w::ACK, 0, 0, &[0;48])[3], w::INVALID);
        l.a.forget_closed(2);
        for _ in 0..8 { l.a.advance(); }
        assert_eq!(l.phase(2, b, w::QUERY), w::UNKNOWN);
        assert_eq!(l.call(2, b, w::ABORT, 0, 0, &[])[3], w::UNCERTAIN);
        assert_eq!(l.call(2, b, w::COMMIT, 0, 0, &[])[3], w::UNCERTAIN);
        l.ok(1, a, w::ACK, 0, 0, w::body(&lost).unwrap());
        assert_eq!(l.call(1, a, w::QUERY, 0, 0, &[])[3], w::HISTORY);
        assert_eq!(l.ctl.events(), io);
        assert!(l.a.frozen() && l.a.pending());
    }
}

#[test]
fn closed_holder_grace_has_one_deadline_and_epoch_components_are_mandatory() {
    for range in [0..16,16..24,24..32] {
        let mut epoch = EPOCH;
        epoch[range].fill(0);
        assert!(Authority::new(epoch, Limits::default()).is_err());
    }
    for sector in [512, 4096] {
        let mut l = Lab::new(sector, Limits { rounds: 3, ..Limits::default() });
        let id = ready(&mut l, 1);
        let lost = l.ok(1, id, w::COMMIT, 0, 0, &[]);
        l.a.forget_closed(1);
        assert!(l.a.watching());
        for _ in 0..2 {
            l.a.advance();
            l.a.forget_closed(1);
            assert_eq!(l.ok(1, id, w::COMMIT, 0, 0, &[]), lost);
            assert_eq!(l.call(2, id, w::QUERY, 0, 0, &[])[3], w::HISTORY);
        }
        l.a.advance();
        assert!(!l.a.watching());
        assert_eq!(l.call(1, id, w::QUERY, 0, 0, &[])[3], w::HISTORY);
        assert_eq!(l.call(1, id, w::ACK, 0, 0, w::body(&lost).unwrap())[3], w::HISTORY);
        let next = l.ok(1, 0, w::ID_NEW, 0, 0, &[]);
        assert!(w::word(&next,16) > id);
        for field in [0,16,24] {
            let mut epoch = EPOCH;
            epoch[field] ^= 1;
            l.a = Authority::new(epoch, Limits::default()).unwrap();
            let fresh = l.raw(1, &w::frame(1, &epoch, 0, w::ID_NEW));
            assert_eq!((fresh[3], w::word(&fresh,16)), (0,id));
            for op in [w::QUERY,w::COMMIT,w::ABORT,w::ACK] {
                assert_eq!(l.call(1, id, op, 0, 0, &[])[3], w::HISTORY);
            }
        }
    }
}

fn fixture(sector: u32, parity: bool) -> Lab {
    let mut l = Lab::new(sector, Limits::default());
    if parity { l.fs.create("/parity").unwrap(); }
    l
}

#[derive(Debug, PartialEq, Eq)]
struct View {
    receipt: [u8;48],
    slots: [u64;2],
    accounting: VolumeAccounting,
    files: Vec<(Stat, Times, Vec<u8>)>,
}

fn independent(snapshot: &SimSnapshot, mode: Mode) -> Option<View> {
    let report = check_image(&snapshot.device(), IDS);
    let fs = match Engine::mount_current(snapshot.device(), IDS, mode) {
        Ok(fs) => fs,
        Err(Error::Corrupt(_)) => {
            assert!(!matches!(report.pair, PairStatus::Verified { .. }));
            return None;
        }
        Err(e) => panic!("unexpected remount error: {e:?}"),
    };
    let PairStatus::Verified { slot } = report.pair else { panic!("unverified pair mounted") };
    let slots = report.slots.map(|s| {
        assert!(s.issue.is_none());
        s.anchor.unwrap().manifest.birth
    });
    assert_eq!(slots[slot], fs.receipt().birth);
    fs.verify().unwrap();
    let files = ["/a", "/b", "/dir/n"].map(|p| {
        let stat = fs.stat(p).unwrap();
        let data = fs.inspect_id(stat.id, 0, 64).unwrap();
        (stat, fs.times(p).unwrap(), data)
    });
    Some(View { receipt: fs.receipt().to_bytes(), slots, accounting: fs.accounting().unwrap(), files: files.into() })
}

#[test]
fn every_publication_event_through_the_actual_service_arbiter() {
    for sector in [512, 4096] {
        for parity in [false, true] {
            let mut l = fixture(sector, parity);
            let orig = l.ctl.snapshot();
            let old = independent(&orig, Mode::ReadOnly).unwrap();
            let t = ready(&mut l, 1);
            l.ctl.trace(None, None);
            assert_eq!(l.phase(1, t, w::COMMIT), w::COMMITTED);
            let final_image = l.ctl.snapshot();
            let new = independent(&final_image, Mode::ReadOnly).unwrap();
            assert_ne!(old, new);
            let slot = l.fs.receipt().birth % 2;
            let old_anchor = orig.device().read(slot).unwrap();
            let new_anchor = final_image.device().read(slot).unwrap();
            let events = l.ctl.events();
            let index = |e| events.iter().position(|x| *x == e).unwrap();
            let anchor = index(Event::BeforeWrite(slot));
            let submitted = index(Event::WriteSubmitted(slot));
            let f2 = index(Event::FlushEffect(2));
            assert!(index(Event::FlushCompleted(1)) < anchor && submitted < f2);
            let mut counts = [0;3];
            let mut rows = Vec::new();
            let policies = [
                Persistence::None, Persistence::Newest(2),
                Persistence::Sectors { block: slot, mask: 1 },
                Persistence::Prefix { block: slot, bytes: 128 },
                Persistence::Prefix { block: slot, bytes: 32 },
                Persistence::Prefix { block: slot, bytes: 80 },
                Persistence::Prefix { block: slot, bytes: 4096 },
            ];
            for (i, event) in events.iter().enumerate() {
                for (p, policy) in policies.iter().enumerate() {
                    let mut subject = fixture(sector, parity);
                    let tx = ready(&mut subject, 1);
                    subject.ctl.trace(Some(i), None);
                    let failed = subject.call(1, tx, w::COMMIT, 0, 0, &[]);
                    assert_ne!(failed[3], 0);
                    let state = subject.phase(1, tx, w::QUERY);
                    assert_eq!(state, if i < anchor { w::ABORTED } else { w::UNKNOWN });
                    if state == w::UNKNOWN {
                        subject.a.forget_closed(1);
                        assert_eq!(subject.call(1,tx,w::ABORT,0,0,&[])[3],w::UNCERTAIN);
                        assert_eq!(subject.call(1,tx,w::COMMIT,0,0,&[])[3],w::UNCERTAIN);
                    }
                    subject.ctl.power_cut(*policy).unwrap();
                    let snap = subject.ctl.snapshot();
                    let on_disk = snap.device().read(slot).unwrap();
                    let outcome = if on_disk == old_anchor { 0 } else if on_disk == new_anchor { 1 } else { 2 };
                    if i < submitted { assert_eq!(outcome, 0); }
                    if i >= f2 { assert_eq!(outcome, 1); }
                    let wanted = [Some(&old),Some(&new),None][outcome];
                    for mode in [Mode::ReadOnly, Mode::ReadWrite] {
                        assert_eq!(independent(&snap, mode).as_ref(), wanted, "{sector}/{slot}/{i}/{p}");
                    }
                    let name = ["old","new","RecoveryRequired"][outcome];
                    if counts[outcome] == 0 {
                        evidence(&format!("crash-{sector}-{slot}-{name}.raw"), &snap.bytes().unwrap());
                    }
                    counts[outcome] += 1;
                    rows.push(serde_json::json!({"index":i,"event":format!("{event:?}"),
                        "persistence":format!("{policy:?}"),"caller_error":failed[3],"ledger_state":state,"volume":name}));
                }
            }
            assert!(counts.iter().all(|n| *n > 0));
            println!("T4_CRASH sector={sector} slot={slot} old/new/refused={counts:?}");
            evidence(&format!("boundaries-{sector}-{slot}.json"), &serde_json::to_vec(&rows).unwrap());
        }
    }
}

#[test]
fn identical_restored_media_cannot_decide_two_distinct_histories() {
    for sector in [512, 4096] {
        let mut a = fixture(sector,false);
        let mut b = fixture(sector,false);
        let checkpoint = b.ctl.snapshot();
        let id_a = ready(&mut a,1);
        let id_b = ready(&mut b,1);
        assert_eq!(id_a, id_b);
        assert_eq!(a.phase(1,id_a,w::ABORT),w::ABORTED);
        let confirmed = b.ok(1,id_b,w::COMMIT,0,0,&[]);
        assert_eq!(w::word(&confirmed,24),u64::from(w::COMMITTED));
        assert_ne!(a.ctl.snapshot().bytes().unwrap(), b.ctl.snapshot().bytes().unwrap());
        evidence(&format!("history-confirmed-{sector}.raw"),&b.ctl.snapshot().bytes().unwrap());
        evidence(&format!("history-confirmed-{sector}.receipt"),&confirmed);
        // Replace every differing stable block on this stopped disposable device.
        let previous = checkpoint.device();
        let current = b.ctl.snapshot().device();
        for n in 0..previous.blocks() {
            let v = previous.read(n).unwrap();
            if v != current.read(n).unwrap() { b.ctl.replace_stable(n,v).unwrap(); }
        }
        let histories = [a.ctl.snapshot(), b.ctl.snapshot()];
        assert_eq!(histories[0].bytes().unwrap(), histories[1].bytes().unwrap());
        assert_eq!(independent(&histories[0], Mode::ReadOnly), independent(&histories[1], Mode::ReadOnly));
        for (lab,image,label) in [(&mut a,&histories[0],"aborted"),(&mut b,&histories[1],"restored")] {
            evidence(&format!("history-{label}-{sector}.raw"),&image.bytes().unwrap());
            lab.fs = Engine::mount_current(image.device(),IDS,Mode::ReadOnly).unwrap();
            lab.a = Authority::new([8;32],Limits::default()).unwrap();
            assert_eq!(lab.call(1,id_a,w::QUERY,0,0,&[])[3],w::HISTORY);
            assert_eq!(lab.published("/a"),b"old");
        }
    }
}

#[cfg(target_os = "macos")]
#[path = "transactions_t4/measure.rs"]
mod measure;

#[path = "transactions_t4/rights.rs"]
mod rights;
