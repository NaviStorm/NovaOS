#[path = "../../user/input/hid.rs"]
mod hid;
#[path = "../../user/input/layout.rs"]
mod layout;
#[path = "../../user/input/set2.rs"]
mod set2;
use hid::{Edge, Error, Event, Keyboard};
use layout::{Composer, Layout};
const CONFIG: &[u8] = &[
    9, 2, 34, 0, 1, 1, 0, 128, 50, 9, 4, 0, 0, 1, 3, 1, 1, 0, 9, 33, 17, 1, 0, 1, 34, 63, 0, 7, 5,
    129, 3, 8, 0, 7,
];
fn packet(mods: u8, keys: &[u8]) -> [u8; 8] {
    let mut p = [0; 8];
    p[0] = mods;
    p[2..2 + keys.len()].copy_from_slice(keys);
    p
}
fn key(k: u8, m: u8) -> Event {
    Event {
        usage: k,
        edge: Edge::Down,
        modifiers: m,
    }
}
fn text(l: Layout, seq: &[Event]) -> String {
    let mut t = String::new();
    let mut c = Composer::default();
    for &e in seq {
        c.text(l, e, |v| t.push(v))
    }
    t
}

#[test]
fn discover_by_interface_and_endpoint() {
    let mut c = CONFIG.to_vec();
    c[11] = 9;
    c[29] = 0x85;
    assert_eq!(hid::discover(&c, 9), Ok(0x85));
    assert_eq!(hid::discover(&c, 0), Err(Error::Descriptor));
    for (idx, v) in [
        (2, 33),
        (19, 0),
        (25, 0),
        (13, 2),
        (9, 0),
        (14, 8),
        (16, 2),
        (27, 2),
        (29, 1),
        (30, 2),
        (31, 7),
        (33, 0),
    ] {
        let mut c = CONFIG.to_vec();
        c[idx] = v;
        assert!(hid::discover(&c, 0).is_err(), "{idx}");
    }
    for n in 0..CONFIG.len() {
        assert!(hid::discover(&CONFIG[..n], 0).is_err())
    }
}
#[test]
fn ambiguous_endpoint_and_interface_are_rejected() {
    for s in [&CONFIG[9..18], &CONFIG[27..34]] {
        let mut b = CONFIG.to_vec();
        b.extend_from_slice(s);
        b[2] = b.len() as u8;
        assert!(hid::discover(&b, 0).is_err());
    }
}
#[test]
fn down_up_modifiers_and_permutation() {
    let mut k = Keyboard::default();
    let mut v = Vec::new();
    for p in [
        packet(2, &[4, 20]),
        packet(2, &[20, 4]),
        packet(0, &[20]),
        packet(0, &[]),
    ] {
        k.report(&p, 0, |e| v.push((e.usage, e.edge, e.modifiers)))
            .unwrap();
    }
    assert_eq!(
        v,
        [
            (0xe1, Edge::Down, 2),
            (4, Edge::Down, 2),
            (20, Edge::Down, 2),
            (4, Edge::Up, 2),
            (0xe1, Edge::Up, 0),
            (20, Edge::Up, 0)
        ]
    );
}
#[test]
fn malformed_atomic_and_rollover() {
    let mut k = Keyboard::default();
    let mut v = Vec::new();
    k.report(&packet(0, &[4]), 0, |e| v.push(e)).unwrap();
    for p in [
        vec![0u8; 7],
        vec![0; 9],
        packet(0, &[4, 4]).to_vec(),
        packet(0, &[0xe1]).to_vec(),
    ] {
        assert_eq!(k.report(&p, 10, |_| panic!()), Err(Error::Report));
    }
    assert_eq!(
        k.report(&packet(0, &[1]), 25, |_| panic!()),
        Err(Error::Rollover)
    );
    assert!(k.deadline().is_none());
    k.report(&packet(0, &[]), 40, |e| v.push(e)).unwrap();
    assert_eq!(
        v.iter().map(|v| v.edge).collect::<Vec<_>>(),
        [Edge::Down, Edge::Up]
    );
}
#[test]
fn repeat_clock_release_and_overflow() {
    let mut k = Keyboard::default();
    let mut v = Vec::new();
    k.report(&packet(0, &[4]), 100, |_| ()).unwrap();
    k.tick(599, |_| panic!());
    k.tick(600, |e| v.push(e));
    k.tick(5000, |e| v.push(e));
    assert_eq!(v.len(), 2);
    assert!(v.iter().all(|e| e.edge == Edge::Repeat));
    k.report(&packet(0, &[]), 5001, |_| ()).unwrap();
    k.tick(u64::MAX, |_| panic!());
    k.report(&packet(0, &[4]), u64::MAX, |_| ()).unwrap();
    assert_eq!(k.deadline(), None);
}
#[test]
fn detach_releases_every_key_and_modifier() {
    let mut k = Keyboard::default();
    k.report(&packet(0x42, &[4, 20]), 0, |_| ()).unwrap();
    let mut v = Vec::new();
    k.detach(|e| v.push(e));
    k.detach(|_| panic!());
    assert_eq!(v.len(), 4);
    assert!(v.iter().all(|e| e.edge == Edge::Up));
    assert_eq!(
        k.report(&packet(0, &[5]), 1, |_| panic!()),
        Err(Error::Detached)
    );
}
#[test]
fn independent_devices_and_composition() {
    let mut left = Keyboard::default();
    let mut right = Keyboard::default();
    left.report(&packet(2, &[4]), 1, |_| ()).unwrap();
    right
        .report(&packet(0, &[4]), 2, |e| assert_eq!(e.modifiers, 0))
        .unwrap();
    left.detach(|_| ());
    assert_eq!(right.deadline(), Some(502));
    assert_eq!(
        text(Layout::Fr, &[key(47, 0), key(8, 0), key(47, 2), key(12, 0)]),
        "êï"
    );
    assert_eq!(text(Layout::Fr, &[key(47, 0), key(5, 0)]), "^b");
}
#[test]
fn azerty_qwerty_modifiers_and_shortcuts() {
    let seq = [
        key(4, 0),
        key(20, 2),
        key(31, 0),
        key(31, 2),
        key(8, 0x40),
        key(4, 1),
        key(53, 0),
        key(40, 0),
    ];
    assert_eq!(text(Layout::Fr, &seq), "qAé2€²\n");
    assert_eq!(text(Layout::Us, &seq), "aQ2@\x60\n");
    assert_eq!(text(Layout::Fr, &[key(57, 0), key(4, 0), key(20, 2)]), "Qa");
}
#[test]
fn supported_usages_do_not_escape_tables() {
    for l in [Layout::Fr, Layout::Us] {
        for k in 0..=255 {
            for m in [0, 2, 0x40, 0x80] {
                let _ = text(l, &[key(k, m)]);
            }
        }
    }
}
#[test]
fn set2_break_repeat_right_alt() {
    let mut d = set2::Set2::default();
    let v = [0xe0, 0x11, 0x24, 0x24, 0xf0, 0x24, 0xe0, 0xf0, 0x11]
        .into_iter()
        .filter_map(|b| d.byte(b))
        .collect::<Vec<_>>();
    assert_eq!(v.len(), 5);
    assert_eq!(v[0], key(0xe6, 64));
    assert_eq!(v[1], key(8, 64));
    assert_eq!(v[2].edge, Edge::Repeat);
    assert_eq!(v[4].modifiers, 0);
}
#[test]
fn measured_user_decode() {
    use std::{hint::black_box, mem::size_of, time::Instant};
    let mut times = Vec::with_capacity(20_000);
    let mut kb = Keyboard::default();
    let mut layout = Composer::default();
    for i in 0..20_000 {
        let t = Instant::now();
        for p in [packet(0, &[4]), [0; 8]] {
            kb.report(black_box(&p), i, |e| {
                layout.text(Layout::Fr, e, |c| {
                    black_box(c);
                })
            })
            .unwrap();
        }
        times.push(t.elapsed().as_nanos());
    }
    times.sort_unstable();
    println!(
        "input6d clock=host_monotonic unit=ns down_up={} p50={} p99={} keyboard_bytes={} composer_bytes={} set2_bytes={}",
        times.len(),
        times[(times.len() - 1) / 2],
        times[(times.len() * 99).div_ceil(100) - 1],
        size_of::<Keyboard>(),
        size_of::<Composer>(),
        size_of::<set2::Set2>()
    );
}

#[test]
fn wire_generation_and_session_isolation() {
    let e = key(4, 2);
    assert_eq!(Event::decode(&e.encode(9)), Some((9, e)));
    for bad in [
        e.encode(0),
        [2, 1, 4, 0, 1, 0, 0, 0],
        [1, 3, 4, 0, 1, 0, 0, 0],
        [1, 1, 0, 0, 1, 0, 0, 0],
    ] {
        assert_eq!(Event::decode(&bad), None);
    }
    let mut a = hid::wire::Route::default();
    let mut b = hid::wire::Route::default();
    assert!(a.accept(1) && b.accept(1));
    assert!(!a.accept(2));
    assert!(a.detach(1));
    assert!(!a.accept(1) && !a.detach(1));
    assert!(b.accept(1) && a.accept(2));
}
