// SPDX-License-Identifier: MPL-2.0
//! Enumerate successful/blocked operations of two real client programs. Validate their
//! recorded observations independently against the two legal serial orders.
use super::*;
#[derive(Clone, Default)]
struct Actor {
    phase: u8,
    id: u64,
    observed: Option<u8>,
    published: bool,
    attempts: u8,
}
fn step(l: &mut Lab, o: u64, a: &mut Actor, first: u64) {
    let second = 3 - first;
    match a.phase {
        0 => {
            a.id = l.begin(o, &[(first, 0), (second, 1)]);
            a.attempts += 1;
            a.phase = 1
        }
        1 => {
            let r = l.call(o, a.id, w::RESERVE, 0, 0, &[]);
            if r[3] == w::STALE {
                a.phase = 5;
                return;
            }
            assert_eq!(r[3], 0);
            if w::word(&r, 24) == u64::from(w::ACTIVE) {
                a.phase = 2;
            }
        }
        2 => {
            let mut body = [0; 9];
            body[8] = 1;
            let r = l.call(o, a.id, w::READ, 1, first, &body);
            if r[3] == w::STALE {
                a.phase = 5;
                return;
            }
            assert_eq!(r[3], 0);
            let val = w::body(&r).unwrap()[0];
            assert!(matches!(val, 0 | 1));
            a.observed = Some(val);
            if val == 1 {
                assert_eq!(l.write(o, a.id, 2, second, &[0])[3], 0)
            }
            l.phase(o, a.id, w::PREPARE);
            a.phase = 3
        }
        3 => {
            l.phase(o, a.id, w::COMMIT);
            a.published = true;
            a.phase = 4
        }
        4 => (),
        5 => {
            assert_eq!(l.phase(o, a.id, w::QUERY), w::CONFLICT);
            l.ok(o, a.id, w::ACK, 0, 0, &[]);
            a.phase = 0;
            a.observed = None;
        }
        _ => unreachable!(),
    }
}
#[test]
fn crossed_read_write_serial_order_and_fifo() {
    for sector in [512, 4096] {
        let mut schedules = 0;
        let mut retries = 0;
        for prefix in 0u16..256 {
            if prefix.count_ones() != 4 {
                continue;
            }
            let mut l = Lab::new(sector, Limits::default());
            l.fs.write("/a", 0, &[1]).unwrap();
            l.fs.write("/b", 0, &[1]).unwrap();
            let mut actors = [Actor::default(), Actor::default()];
            let mut first_finished = None;
            for tick in 0..32 {
                let idx = if tick < 8 {
                    ((prefix >> tick) & 1) as usize
                } else {
                    tick % 2
                };
                step(&mut l, idx as u64 + 1, &mut actors[idx], idx as u64 + 1);
                let edges = l.a.wait_edges();
                assert!(edges.len() <= 1, "cycle in two-actor graph: {edges:?}");
                if actors[idx].published && first_finished.is_none() {
                    first_finished = Some(idx)
                }
                if actors.iter().all(|a| a.published) {
                    break;
                }
            }
            assert!(actors.iter().all(|a| a.published));
            let first = first_finished.unwrap();
            let second = 1 - first;
            assert_eq!(actors[first].observed, Some(1));
            assert_eq!(actors[second].observed, Some(0));
            let data = [l.published("/a")[0], l.published("/b")[0]];
            assert_eq!(data[first], 1);
            assert_eq!(data[second], 0);
            retries += usize::from(actors[0].attempts + actors[1].attempts - 2);
            schedules += 1;
        }
        println!("T3_SERIAL sector={sector} complete={schedules} stale_retries={retries}");
        assert_eq!(schedules, 70);
        assert!(retries > 0)
    }
}
#[test]
fn legacy_pressure_owned_credit_and_no_partial_admission() {
    let mut l = Lab::new(512, Limits::default());
    l.a.set_legacy(true);
    let id = l.begin(1, &[(1, 1), (2, 1)]);
    assert_eq!(l.phase(1, id, w::RESERVE), w::WAITING);
    assert!(l.a.draining());
    let other = l.begin(2, &[(2, 1)]);
    assert_eq!(l.phase(2, other, w::RESERVE), w::WAITING);
    assert_eq!(l.write(1, id, 1, 1, b"bad")[3], w::BUSY);
    assert_eq!(l.published("/a"), b"old");
    l.a.set_legacy(false);
    assert_eq!(l.phase(1, id, w::QUERY), w::ACTIVE);
    assert_eq!(l.phase(2, other, w::QUERY), w::WAITING);
    l.phase(1, id, w::ABORT);
    assert_eq!(l.phase(2, other, w::QUERY), w::ACTIVE);
}
#[test]
fn real_full_volume_leaves_prior_commit_intact() {
    for sector in [512, 4096] {
        let mut l = Lab::new(sector, Limits::default());
        let mut confirmed = 0;
        for index in 0u64..512 {
            let old = l.fs.receipt();
            let id = l.begin(1, &[(1, 1), (2, 1)]);
            l.phase(1, id, w::RESERVE);
            let marker = index.to_le_bytes();
            l.ctl.trace(None, None);
            let first = l.write(1, id, 1, 2, &marker);
            let mut page = (index * 4096).to_le_bytes().to_vec();
            page.extend_from_slice(&[91; 48]);
            let r = if first[3] == 0 {
                l.call(1, id, w::WRITE, 2, 1, &page)
            } else {
                first
            };
            if r[3] == 23 {
                assert_eq!(old, l.fs.receipt());
                assert!(l.ctl.events().is_empty());
                assert_eq!(l.phase(1, id, w::QUERY), w::ABORTED);
                assert_eq!(&l.published("/b")[..8], &(index - 1).to_le_bytes());
                println!("T3_FULL sector={sector} confirmed={confirmed} refused_before_io=1");
                break;
            }
            assert_eq!(r[3], 0);
            l.phase(1, id, w::PREPARE);
            let r = l.ok(1, id, w::COMMIT, 0, 0, &[]);
            l.ok(1, id, w::ACK, 0, 0, w::body(&r).unwrap());
            confirmed += 1;
        }
        assert!((1..512).contains(&confirmed));
    }
}

#[test]
fn only_a_live_valid_declared_owner_can_start_legacy_drain() {
    let mut l = Lab::new(512, Limits::default());
    let id = l.begin(1, &[(1, 1)]);
    let head = l.fs.receipt();
    let req = w::frame(1, &EPOCH, id, w::RESERVE);
    let cap = |k| l.caps.get(&(1, k)).copied();
    assert!(l.a.valid_declaration(1, &req, head, &cap));
    assert!(!l.a.valid_declaration(2, &req, head, &cap));
    assert!(!l.a.valid_declaration(1, &req, head, &|_| None));
    for offset in [3usize, 4, 6, 7, 8, 16, 24, 32, 40, 127] {
        let mut invalid = req;
        invalid[offset] ^= 1;
        assert!(
            !l.a.valid_declaration(1, &invalid, head, &cap),
            "offset {offset}"
        );
    }
    l.a.revoke(1);
    assert!(!l.a.valid_declaration(1, &req, head, &cap));
}
