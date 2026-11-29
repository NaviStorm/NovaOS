// SPDX-License-Identifier: MPL-2.0
//! Run only via the exclusive Darwin bench, one test thread.
use super::*;
use novafs::device::FileImage;
use novafs::{Block, Device};
use serde_json::json;
use std::{cell::Cell, rc::Rc, sync::atomic::Ordering::Relaxed, time::Instant};
#[path = "../../lab/thread_clock.rs"]
mod clock;
#[allow(dead_code)]
#[path = "../../lab/heap_meter.rs"]
mod heap;

struct Counted {
    disk: FileImage,
    io: Rc<Cell<[u64; 3]>>,
}
impl Counted {
    fn tick(&self, op: usize) {
        let mut v = self.io.get();
        v[op] += 1;
        self.io.set(v)
    }
}
impl Device for Counted {
    fn blocks(&self) -> u64 {
        self.disk.blocks()
    }
    fn read(&self, i: u64) -> novafs::Result<Block> {
        self.tick(0);
        self.disk.read(i)
    }
    fn write(&mut self, i: u64, b: &Block) -> novafs::Result<()> {
        self.tick(1);
        self.disk.write(i, b)
    }
    fn flush(&mut self) -> novafs::Result<()> {
        self.tick(2);
        self.disk.flush()
    }
}
fn elapsed(start: Instant) -> u64 {
    start.elapsed().as_nanos().try_into().unwrap()
}
fn heap_now() -> usize {
    heap::LIVE.load(Relaxed)
}
fn delta_io(after: [u64; 3], before: [u64; 3]) -> [u64; 3] {
    std::array::from_fn(|i| after[i] - before[i])
}
#[test]
#[ignore = "Run in an exclusive measurement slot with a private temp directory"]
fn exclusive_costs() {
    let scratch = std::path::PathBuf::from(std::env::var_os("NOVAOS_TMPDIR").unwrap());
    let cpu_check = clock::calibrate();
    let mut cells = vec![];
    for sector in [512, 4096] {
        let io = Rc::new(Cell::new([0; 3]));
        let d = Counted {
            disk: FileImage::create(512, sector).unwrap(),
            io: io.clone(),
        };
        let mut fs = Engine::format_p9(d, IDS, Atime::No, None).unwrap();
        fs.set_cache_budget(0).unwrap();
        fs.create("/a").unwrap();
        fs.create("/b").unwrap();
        let ids = [fs.stat("/a").unwrap().id, fs.stat("/b").unwrap().id];
        let mut arb = Authority::new(EPOCH, Limits::default()).unwrap();
        let mut send = |owner: u64, id: u64, op: u8, a: u64, b: u64, data: &[u8]| {
            let mut q = w::frame(owner, &EPOCH, id, op);
            w::set(&mut q, 24, a);
            w::set(&mut q, 32, b);
            assert!(w::put(&mut q, data));
            arb.request(
                &mut fs,
                owner,
                &q,
                |key| {
                    key.checked_sub(1)
                        .and_then(|k| ids.get(k as usize))
                        .map(|&id| Cap {
                            id,
                            directory: false,
                            rights: 3,
                        })
                },
                |_| false,
            )
        };
        for mode in [0u64, 1] {
            let mut samples = Vec::with_capacity(128);
            for iter in 0..132 {
                let mem = heap_now();
                heap::PHASE_PEAK.store(mem, Relaxed);
                let cpu = clock::thread_cpu_ns();
                let wall = Instant::now();
                let ticket = send(1, 0, w::ID_NEW, 0, 0, &[]);
                assert_eq!(ticket[3], 0);
                let id = w::word(&ticket, 16);
                assert_eq!(send(1, id, w::BEGIN, 0, 0, &[])[3], 0);
                for key in [1, 2] {
                    assert_eq!(send(1, id, w::DECLARE, key, mode, &[])[3], 0)
                }
                let reserve = Instant::now();
                assert_eq!(
                    w::word(&send(1, id, w::RESERVE, 0, 0, &[]), 24),
                    u64::from(w::ACTIVE)
                );
                let reserve_ns = elapsed(reserve);
                let admission_ns = elapsed(wall);
                let held = heap_now() as i64 - mem as i64;
                let mut prep = 0;
                let mut publication = 0;
                let mut conflict = 0;
                let mut decision_io = [0; 3];
                let mut stage_io = [0; 3];
                if mode == 1 {
                    // Same complete head, disjoint input object owned by each contender is tested
                    // separately below. This run measures a two-object exclusive publication.
                    let before = io.get();
                    let start = Instant::now();
                    let mut data = [0u8; 56];
                    data[8..].fill((iter + 1) as u8);
                    for key in [1, 2] {
                        assert_eq!(send(1, id, w::WRITE, key, key, &data)[3], 0)
                    }
                    assert_eq!(send(1, id, w::PREPARE, 0, 0, &[])[3], 0);
                    prep = elapsed(start);
                    stage_io = delta_io(io.get(), before);
                    assert_eq!(&stage_io[1..], &[0, 0]);
                    let before = io.get();
                    let begin = Instant::now();
                    let decision = send(1, id, w::COMMIT, 0, 0, &[]);
                    publication = elapsed(begin);
                    assert_eq!(w::word(&decision, 24), u64::from(w::COMMITTED));
                    decision_io = delta_io(io.get(), before);
                    assert_eq!(decision_io[2], 2);
                    assert_eq!(send(1, id, w::ACK, 0, 0, w::body(&decision).unwrap())[3], 0);
                } else {
                    assert_eq!(send(1, id, w::ABORT, 0, 0, &[])[3], 0);
                    assert_eq!(send(1, id, w::ACK, 0, 0, &[])[3], 0);
                }
                let cpu_ns = clock::thread_cpu_ns() - cpu;
                let peak = heap::PHASE_PEAK.load(Relaxed).saturating_sub(mem);
                if mode == 1 {
                    let mut tickets = [0u64; 2];
                    for (i, key) in [1, 2].into_iter().enumerate() {
                        let owner = key;
                        let t = w::word(&send(owner, 0, w::ID_NEW, 0, 0, &[]), 16);
                        tickets[i] = t;
                        for (op, a, b) in
                            [(w::BEGIN, 0, 0), (w::DECLARE, key, 1), (w::RESERVE, 0, 0)]
                        {
                            assert_eq!(send(owner, t, op, a, b, &[])[3], 0)
                        }
                        assert_eq!(
                            send(
                                owner,
                                t,
                                w::WRITE,
                                1,
                                key,
                                &[0, 0, 0, 0, 0, 0, 0, 0, !(iter as u8 + 1)]
                            )[3],
                            0
                        );
                        assert_eq!(send(owner, t, w::PREPARE, 0, 0, &[])[3], 0);
                    }
                    let ok = send(1, tickets[0], w::COMMIT, 0, 0, &[]);
                    assert_eq!(ok[3], 0);
                    let start = Instant::now();
                    let before = io.get();
                    assert_eq!(send(2, tickets[1], w::COMMIT, 0, 0, &[])[3], w::STALE);
                    conflict = elapsed(start);
                    assert_eq!(delta_io(io.get(), before), [0; 3]);
                    assert_eq!(
                        send(1, tickets[0], w::ACK, 0, 0, w::body(&ok).unwrap())[3],
                        0
                    );
                    assert_eq!(send(2, tickets[1], w::ACK, 0, 0, &[])[3], 0);
                }
                if iter >= 4 {
                    samples.push(json!([
                        admission_ns,
                        reserve_ns,
                        held,
                        prep,
                        publication,
                        peak,
                        cpu_ns,
                        stage_io,
                        decision_io,
                        conflict
                    ]));
                }
            }
            cells.push(json!({"sector":sector,"mode":if mode==1{"X"}else{"S"},"samples":samples}));
        }
        let mut ids = [0u64; 16];
        let mut growth = vec![];
        // Reserve growth-vector capacity before the baseline.
        growth.reserve_exact(16);
        let base = heap_now();
        for (index, t) in ids.iter_mut().enumerate() {
            let o = index as u64 + 1;
            *t = w::word(&send(o, 0, w::ID_NEW, 0, 0, &[]), 16);
            for (op, a, b) in [(w::BEGIN, 0, 0), (w::DECLARE, 1, 1), (w::RESERVE, 0, 0)] {
                let r = send(o, *t, op, a, b, &[]);
                assert_eq!(r[3], 0);
                if op == w::RESERVE {
                    assert_eq!(
                        w::word(&r, 24),
                        u64::from(if index == 0 { w::ACTIVE } else { w::WAITING })
                    );
                }
            }
            growth.push(heap_now() as i64 - base as i64)
        }
        let start = Instant::now();
        for (i, t) in ids.into_iter().enumerate() {
            let owner = i as u64 + 1;
            assert_eq!(
                w::word(&send(owner, t, w::QUERY, 0, 0, &[]), 24),
                u64::from(w::ACTIVE)
            );
            assert_eq!(send(owner, t, w::ABORT, 0, 0, &[])[3], 0);
            assert_eq!(send(owner, t, w::ACK, 0, 0, &[])[3], 0);
        }
        cells.push(
            json!({"sector":sector,"fifo16_heap_delta":growth,"fifo16_drain_ns":elapsed(start)}),
        );
    }
    let output = json!({"architecture":std::env::consts::ARCH,"clock":cpu_check,"device":"FileImage+sync_all; cache=0; 4 warm-ups; 128 retained per cell",
        "columns":["admission_ns","reserve_ns","retained_heap_bytes","two_writes_prepare_ns","commit_ns","peak_heap_bytes","thread_cpu_ns","stage_rwf","commit_rwf","disjoint_conflict_ns"],"cells":cells});
    std::fs::write(
        scratch.join(format!("measure-{}.json", std::env::consts::ARCH)),
        serde_json::to_vec_pretty(&output).unwrap(),
    )
    .unwrap();
}
