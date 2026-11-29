// SPDX-License-Identifier: MPL-2.0
#![cfg(feature = "experimental-transactions")]
use novafs::device::{Event, Persistence, SimControl, SimDevice, SimFault, SimSnapshot};
use novafs::time::{Atime, Clock, Timestamp};
use novafs::{
    Batch, BatchCondition, BatchOp, BatchState, BatchTarget, BatchWriter, Device, Engine, Error,
    Ids, Kind, Mode, PairStatus, Result, check_image,
};
use std::sync::Arc;

const IDS: Ids = Ids {
    fs: [11; 16],
    lv: [29; 16],
};
struct Fixed;
impl Clock for Fixed {
    fn now(&self) -> Timestamp {
        Timestamp::utc(123456, 0).unwrap()
    }
}

fn fixture(sector: u32, odd: bool) -> Result<SimSnapshot> {
    let d = SimDevice::new(384, sector)?;
    let ctl = d.control();
    let mut fs = Engine::format_p9(d, IDS, Atime::No, Some(Arc::new(Fixed)))?;
    for p in ["/a", "/b", "/obsolete"] {
        fs.create(p)?;
        fs.write(p, 0, p.as_bytes())?;
    }
    if odd {
        fs.mkdir("/parity")?;
    }
    Ok(ctl.snapshot())
}

fn mount(s: &SimSnapshot) -> Result<(Engine<SimDevice>, SimControl)> {
    let d = s.device();
    let c = d.control();
    let mut fs = Engine::mount_current(d, IDS, Mode::ReadWrite)?;
    fs.set_clock(Arc::new(Fixed));
    Ok((fs, c))
}

fn put<'a>(p: &'a str, bytes: &'a [u8]) -> BatchOp<'a> {
    BatchOp::Write {
        target: BatchTarget::Path(p),
        offset: 0,
        bytes,
    }
}

fn plan<D: Device>(w: &BatchWriter<D>) -> Result<Batch> {
    let a = w.object("/./a")?;
    let base = w.base();
    w.prepare(
        &base,
        &[
            BatchCondition::Entry("/a", &a),
            BatchCondition::Absent("/d"),
        ],
        &[
            BatchOp::Create {
                path: "/d",
                kind: Kind::Directory,
            },
            BatchOp::Rename {
                from: "a",
                to: "/d/a",
            },
            BatchOp::Write {
                target: BatchTarget::Object(&a),
                offset: 0,
                bytes: b"A2",
            },
            put("/b", b"B2"),
            BatchOp::Create {
                path: "/d/c",
                kind: Kind::File,
            },
            put("/d/c", b"c0"),
            put("/d/c", b"C2"),
            BatchOp::Inspect {
                target: BatchTarget::Path("/d/./a"),
                offset: 0,
                limit: 10,
            },
            BatchOp::Inspect {
                target: BatchTarget::Path("/d/c"),
                offset: 0,
                limit: 10,
            },
            BatchOp::Remove {
                path: "/obsolete",
                kind: Kind::File,
            },
        ],
    )
}

fn signature<D: Device>(fs: &Engine<D>, new: bool, odd: bool) -> Result<()> {
    fs.verify()?;
    let mut names = fs.inspect_dir(fs.root_id(), None, 64)?;
    names.sort();
    let mut expected = if new {
        vec!["b", "d"]
    } else {
        vec!["a", "b", "obsolete"]
    };
    if odd {
        expected.push("parity");
    }
    expected.sort();
    assert_eq!(names, expected);
    if new {
        let mut children = fs.inspect_dir(fs.stat("/d")?.id, None, 64)?;
        children.sort();
        assert_eq!(children, ["a", "c"]);
        for (path, bytes) in [("/d/a", b"A2"), ("/b", b"B2"), ("/d/c", b"C2")] {
            assert_eq!(fs.inspect_id(fs.stat(path)?.id, 0, 32)?, bytes);
        }
    } else {
        for p in ["/a", "/b", "/obsolete"] {
            assert_eq!(fs.inspect_id(fs.stat(p)?.id, 0, 32)?, p.as_bytes());
        }
    }
    Ok(())
}

#[test]
fn seal_private_reads_and_idempotent_local_results() -> Result<()> {
    for sector in [512, 4096] {
        let source = fixture(sector, false)?;
        let (mut fs, c) = mount(&source)?;
        let a = fs.stat("/a")?;
        let before = fs.accounting()?;
        c.trace(None, None);
        {
            let mut writer = BatchWriter::new(&mut fs)?;
            let base = writer.base();
            let mut first = plan(&writer)?;
            let mut stale = writer.prepare(&base, &[], &[put("/a", b"X2")])?;
            assert_eq!(first.inspection(0), Some(b"A2".as_slice()));
            assert_eq!(first.inspection(1), Some(b"C2".as_slice()));
            assert_eq!(first.cost().data_blocks, 3);
            assert!(first.cost().metadata_blocks > 0);
            signature(
                &Engine::mount_current(c.snapshot().device(), IDS, Mode::ReadOnly)?,
                false,
                false,
            )?;
            assert_eq!(source.bytes()?, c.snapshot().bytes()?);
            assert!(c.events().is_empty());
            let head = writer.commit(&mut first)?;
            assert_eq!(head.birth, base.receipt().birth + 1);
            let done = c.events();
            assert_eq!(writer.commit(&mut first)?, head);
            assert!(first.abort().is_err());
            assert!(matches!(writer.commit(&mut stale), Err(Error::Busy)));
            assert_eq!(stale.state(), BatchState::Conflict);
            assert!(matches!(writer.commit(&mut stale), Err(Error::Busy)));
            assert!(matches!(writer.prepare(&base, &[], &[]), Err(Error::Busy)));
            assert_eq!(done, c.events());
            assert_eq!(
                done.iter()
                    .filter(|e| matches!(e, Event::FlushCompleted(_)))
                    .count(),
                2
            );
            assert_eq!(
                done.iter()
                    .filter(|e| matches!(e, Event::WriteSubmitted(0 | 1)))
                    .count(),
                1
            );
        }
        assert_eq!(fs.stat("/d/a")?.id, a.id);
        assert_eq!(fs.accounting()?.logical_bytes, 6);
        assert!(before.logical_bytes > 6);
        signature(&fs, true, false)?;
        signature(
            &Engine::mount_current(source.device(), IDS, Mode::ReadOnly)?,
            false,
            false,
        )?;
    }
    Ok(())
}

#[test]
fn discard_all_costs_aliases_and_preconditions() -> Result<()> {
    for sector in [512, 4096] {
        let src = fixture(sector, false)?;
        let (mut fs, c) = mount(&src)?;
        let before = fs.accounting()?;
        let times = fs.times("/a")?;
        c.trace(None, None);
        let detached;
        let foreign;
        {
            let writer = BatchWriter::new(&mut fs)?;
            let h = writer.base();
            let a = writer.object("/a")?;
            assert_eq!(a.times(), times);
            assert!(matches!(
                writer.prepare(&h, &[BatchCondition::Entry("/b", &a)], &[]),
                Err(Error::Busy)
            ));
            assert!(matches!(
                writer.prepare(&h, &[BatchCondition::Absent("/a")], &[]),
                Err(Error::Exists)
            ));
            assert!(matches!(
                writer.prepare(
                    &h,
                    &[],
                    &[
                        put("/b", b"private"),
                        BatchOp::Rename {
                            from: "/a",
                            to: "/b"
                        }
                    ]
                ),
                Err(Error::Exists)
            ));
            let mut t = plan(&writer)?;
            t.abort()?;
            t.abort()?;
            assert!(t.inspection(0).is_none());
            assert_eq!(t.state(), BatchState::Aborted);
            // The implicit destructor also releases a complete speculative plan.
            drop(plan(&writer)?);
            detached = plan(&writer)?;
            foreign = a;
        }
        let mut detached = detached;
        let mut writer = BatchWriter::new(&mut fs)?;
        assert!(matches!(
            writer.commit(&mut detached),
            Err(Error::Invalid(_))
        ));
        assert!(matches!(
            writer.prepare(
                &writer.base(),
                &[],
                &[BatchOp::Write {
                    target: BatchTarget::Object(&foreign),
                    offset: 0,
                    bytes: b"x"
                }]
            ),
            Err(Error::Invalid(_))
        ));
        detached.abort()?;
        assert!(writer.commit(&mut detached).is_err());
        let mut no_op = writer.prepare(&writer.base(), &[], &[put("/a", b"/a")])?;
        assert_eq!(writer.commit(&mut no_op)?, writer.base().receipt());
        drop(writer);
        fs.set_staging_budget(4096);
        let writer = BatchWriter::new(&mut fs)?;
        assert!(matches!(plan(&writer), Err(Error::NoMemory)));
        drop(writer);
        assert_eq!(fs.accounting()?, before);
        assert_eq!(src.bytes()?, c.snapshot().bytes()?);
        assert!(c.events().is_empty());
        let (reopened, _) = mount(&c.snapshot())?;
        assert_eq!(
            reopened.accounting()?.allocated_blocks,
            before.allocated_blocks
        );
        let mut ro = Engine::mount_current(src.device(), IDS, Mode::ReadOnly)?;
        assert!(matches!(BatchWriter::new(&mut ro), Err(Error::ReadOnly)));
        let mut historical = Engine::format(SimDevice::new(384, sector)?, IDS)?;
        assert!(matches!(
            BatchWriter::new(&mut historical),
            Err(Error::Invalid(_))
        ));
    }
    Ok(())
}

#[test]
fn full_head_excludes_lost_update_skew_and_phantoms() -> Result<()> {
    for sector in [512, 4096] {
        let (mut fs, c) = mount(&fixture(sector, false)?)?;
        let mut w = BatchWriter::new(&mut fs)?;
        for (left, right) in [("/a", "/b"), ("/a", "/a")] {
            let head = w.base();
            let mut first = w.prepare(
                &head,
                &[],
                &[
                    BatchOp::Inspect {
                        target: BatchTarget::Path(right),
                        offset: 0,
                        limit: 32,
                    },
                    put(left, b"first"),
                ],
            )?;
            let mut other = w.prepare(
                &head,
                &[],
                &[
                    BatchOp::Inspect {
                        target: BatchTarget::Path(left),
                        offset: 0,
                        limit: 32,
                    },
                    put(right, b"other"),
                ],
            )?;
            // Make the second iteration an effective change as well.
            if left == right {
                w.commit(&mut other)?;
            } else {
                w.commit(&mut first)?;
            }
            let loser = if left == right {
                &mut first
            } else {
                &mut other
            };
            c.trace(None, None);
            assert!(matches!(w.commit(loser), Err(Error::Busy)));
            assert!(c.events().is_empty());
        }
        let h = w.base();
        let mut observer = w.prepare(
            &h,
            &[BatchCondition::Absent("/ghost")],
            &[put("/b", b"observed")],
        )?;
        let mut creator = w.prepare(
            &h,
            &[],
            &[BatchOp::Create {
                path: "/ghost",
                kind: Kind::File,
            }],
        )?;
        w.commit(&mut creator)?;
        assert!(matches!(w.commit(&mut observer), Err(Error::Busy)));
    }
    Ok(())
}

#[test]
fn every_io_boundary_and_torn_anchor() -> Result<()> {
    for sector in [512, 4096] {
        for odd in [false, true] {
            let src = fixture(sector, odd)?;
            let (mut fs, c) = mount(&src)?;
            let old = fs.receipt();
            let pre = fs.accounting()?;
            let mut w = BatchWriter::new(&mut fs)?;
            let mut nominal = plan(&w)?;
            c.trace(None, None);
            let new = w.commit(&mut nominal)?;
            let events = c.events();
            let slot = new.birth % 2;
            let before = src.device().read(slot)?;
            let after = c.snapshot().device().read(slot)?;
            let index = |event| events.iter().position(|e| *e == event).unwrap();
            let submit = index(Event::WriteSubmitted(slot));
            let f2 = index(Event::FlushEffect(2));
            assert!(index(Event::FlushCompleted(1)) < index(Event::BeforeWrite(slot)));
            assert!(submit < f2);
            let mut counts = [0usize; 3];
            let mut uncertain = 0;
            let mut outcomes = Vec::new();
            for (i, event) in events.iter().enumerate() {
                let mut row = String::new();
                for persist in [
                    Persistence::None,
                    Persistence::Newest(2),
                    Persistence::Sectors {
                        block: slot,
                        mask: 1,
                    },
                    Persistence::Prefix {
                        block: slot,
                        bytes: 80,
                    },
                    Persistence::Prefix {
                        block: slot,
                        bytes: 4096,
                    },
                ] {
                    let (mut fs, c) = mount(&src)?;
                    let mut w = BatchWriter::new(&mut fs)?;
                    let mut b = plan(&w)?;
                    c.trace(Some(i), None);
                    let err = w.commit(&mut b).unwrap_err();
                    if i >= index(Event::BeforeWrite(slot)) {
                        assert!(matches!(err, Error::Publication { .. }));
                        assert_eq!(b.state(), BatchState::Indeterminate);
                        assert!(matches!(b.abort(), Err(Error::UnknownOutcome)));
                        assert!(matches!(w.commit(&mut b), Err(Error::UnknownOutcome)));
                        uncertain += 1;
                    } else {
                        assert_eq!(b.state(), BatchState::Aborted);
                    }
                    c.power_cut(persist)?;
                    let snap = c.snapshot();
                    let anchor = snap.device().read(slot)?;
                    if i < submit {
                        assert_eq!(anchor, before);
                    }
                    if i >= f2 {
                        assert_eq!(anchor, after);
                    }
                    for mode in [Mode::ReadOnly, Mode::ReadWrite] {
                        let mounted = Engine::mount_current(snap.device(), IDS, mode);
                        if anchor == before || anchor == after {
                            let is_new = anchor == after;
                            let read = mounted?;
                            assert_eq!(read.receipt(), if is_new { new } else { old });
                            signature(&read, is_new, odd)?;
                            if !is_new {
                                assert_eq!(
                                    read.accounting()?.allocated_blocks,
                                    pre.allocated_blocks
                                );
                            }
                        } else {
                            assert!(matches!(mounted, Err(Error::Corrupt(_))), "{event:?}");
                        }
                    }
                    let pair = check_image(&snap.device(), IDS).pair;
                    let outcome = if anchor == before {
                        0
                    } else if anchor == after {
                        1
                    } else {
                        2
                    };
                    counts[outcome] += 1;
                    row.push(['O', 'N', 'R'][outcome]);
                    assert_eq!(
                        matches!(pair, PairStatus::Verified { .. }),
                        anchor == before || anchor == after
                    );
                }
                outcomes.push((format!("{event:?}"), row));
            }
            println!(
                "T2_BOUNDARIES {}",
                serde_json::json!({"sector":sector,"slot":slot,"rows":outcomes})
            );
            assert!(counts.iter().all(|n| *n > 0));
            println!(
                "T2_FAULT {}",
                serde_json::json!({"sector":sector,"slot":slot,"events":events.len(),
                "old":counts[0],"new":counts[1],"refused":counts[2],"indeterminate_calls":uncertain})
            );
        }
    }
    Ok(())
}

#[test]
fn error_effects_and_lost_final_reply() -> Result<()> {
    for sector in [512, 4096] {
        let src = fixture(sector, false)?;
        for (ordinal, expected) in [(1, BatchState::Aborted), (2, BatchState::Indeterminate)] {
            let (mut fs, c) = mount(&src)?;
            let mut w = BatchWriter::new(&mut fs)?;
            let mut t = plan(&w)?;
            c.inject(SimFault::Flush {
                ordinal,
                persist_newest: usize::MAX,
            })?;
            assert!(w.commit(&mut t).is_err());
            assert_eq!(t.state(), expected);
            c.power_cut(Persistence::None)?;
            signature(
                &Engine::mount_current(c.snapshot().device(), IDS, Mode::ReadOnly)?,
                ordinal == 2,
                false,
            )?;
        }
        let (mut fs, c) = mount(&src)?;
        let mut w = BatchWriter::new(&mut fs)?;
        let mut t = plan(&w)?;
        let head = w.commit(&mut t)?; // réponse non livrée au client synthétique
        c.trace(None, None);
        assert_eq!(w.commit(&mut t)?, head);
        assert!(c.events().is_empty());
        let mut restored = mount(&src)?.0;
        let mut next = BatchWriter::new(&mut restored)?;
        assert!(next.commit(&mut t).is_err());
        assert_ne!(next.base().receipt(), head);
    }
    Ok(())
}

#[test]
fn saturation_and_recovery_on_disposable_p9() -> Result<()> {
    for sector in [512, 4096] {
        for round in 0..3u8 {
            let dev = SimDevice::new(256, sector)?;
            let ctl = dev.control();
            let mut fs = Engine::format_p9(dev, IDS, Atime::No, Some(Arc::new(Fixed)))?;
            fs.create("/fill")?;
            fs.create("/marker")?;
            let mut count = 0u64;
            let mut stop_before = None;
            for i in 0..256u64 {
                let before = fs.accounting()?;
                let old = fs.receipt();
                let payload = [round + 1; 4096];
                let marker = [(i + 1) as u8];
                let mut w = BatchWriter::new(&mut fs)?;
                let base = w.base();
                ctl.trace(None, None);
                match w.prepare(
                    &base,
                    &[],
                    &[
                        put("/marker", &marker),
                        BatchOp::Write {
                            target: BatchTarget::Path("/fill"),
                            offset: i * 4096,
                            bytes: &payload,
                        },
                    ],
                ) {
                    Ok(mut tx) => {
                        w.commit(&mut tx)?;
                        count += 1;
                    }
                    Err(Error::NoSpace) => {
                        assert!(ctl.events().is_empty());
                        assert_eq!(base.receipt(), old);
                        stop_before = Some(before);
                        break;
                    }
                    Err(e) => return Err(e),
                }
            }
            let before = stop_before.expect("ordinary-space refusal required");
            assert!(count > 0);
            let (mut fs, _) = mount(&ctl.snapshot())?;
            let reopened = fs.accounting()?;
            assert_eq!(reopened.allocated_blocks, before.allocated_blocks);
            assert_eq!(reopened.logical_bytes, before.logical_bytes);
            assert_eq!(fs.stat("/fill")?.size, count * 4096);
            assert_eq!(fs.inspect_id(fs.stat("/marker")?.id, 0, 1)?, [count as u8]);
            fs.verify()?;
            fs.unlink("/fill")?;
            let mut collections = 0;
            while fs.collection_pending()? {
                assert!(collections < 256);
                assert!(fs.collect()?);
                collections += 1;
            }
            let device = fs.unmount()?;
            let mut fresh = Engine::mount_current(device, IDS, Mode::ReadWrite)?;
            let mut writer = BatchWriter::new(&mut fresh)?;
            let mut tx = writer.prepare(
                &writer.base(),
                &[],
                &[
                    BatchOp::Create {
                        path: "/after",
                        kind: Kind::File,
                    },
                    put("/after", b"retry"),
                ],
            )?;
            writer.commit(&mut tx)?;
            let ro = Engine::mount_current(fresh.unmount()?, IDS, Mode::ReadOnly)?;
            assert_eq!(ro.inspect_id(ro.stat("/after")?.id, 0, 5)?, b"retry");
            ro.verify()?;
            println!(
                "T2_FULL {}",
                serde_json::json!({"sector":sector,"round":round,
              "committed_before_refusal":count,"available_at_refusal":before.available_blocks,
              "maintenance_at_refusal":before.maintenance_reserved,"refused_io":0,
              "collections":collections,"retry_after_remount":true})
            );
        }
    }
    Ok(())
}

#[test]
fn old_handles_never_target_recreated_name_and_large_save_refuses_atomically() -> Result<()> {
    for sector in [512, 4096] {
        let src = fixture(sector, false)?;
        let (mut fs, c) = mount(&src)?;
        let mut w = BatchWriter::new(&mut fs)?;
        let base = w.base();
        let old = w.object("/a")?;
        c.trace(None, None);
        assert!(matches!(
            w.prepare(
                &base,
                &[],
                &[
                    BatchOp::Remove {
                        path: "/a",
                        kind: Kind::File
                    },
                    BatchOp::Create {
                        path: "/a",
                        kind: Kind::File
                    },
                    BatchOp::Write {
                        target: BatchTarget::Object(&old),
                        offset: 0,
                        bytes: b"never"
                    }
                ]
            ),
            Err(Error::NotFound)
        ));
        let bytes = vec![99; 65536];
        let ops: Vec<_> = (0..64u64)
            .map(|i| BatchOp::Write {
                target: BatchTarget::Path("/a"),
                offset: i * 65536,
                bytes: &bytes,
            })
            .collect();
        assert!(matches!(
            w.prepare(&base, &[], &ops),
            Err(Error::Limit("données CoW"))
        ));
        let mut detached = w.prepare(&base, &[], &[put("/b", b"other")])?;
        let (mut identical, _) = mount(&src)?;
        let mut other = BatchWriter::new(&mut identical)?;
        assert_eq!(other.base().receipt(), base.receipt());
        assert!(matches!(
            other.commit(&mut detached),
            Err(Error::Invalid(_))
        ));
        detached.abort()?;
        assert_eq!(w.base().receipt(), base.receipt());
        assert!(c.events().is_empty());
        assert_eq!(src.bytes()?, c.snapshot().bytes()?);
        let mut same = w.prepare(&base, &[], &[])?;
        assert_eq!(w.commit(&mut same)?, base.receipt());
    }
    Ok(())
}

struct ReadSide<'a>(&'a SimDevice);
impl Device for ReadSide<'_> {
    fn blocks(&self) -> u64 {
        self.0.blocks()
    }
    fn read(&self, b: u64) -> Result<novafs::Block> {
        self.0.read(b)
    }
    fn write(&mut self, _: u64, _: &novafs::Block) -> Result<()> {
        panic!("read-only observer wrote")
    }
    fn flush(&mut self) -> Result<()> {
        panic!("read-only observer flushed")
    }
}

// The writer pauses between calls. This second engine reads the visible device cache
// directly, including accepted bytes which have not yet passed F2.
struct Witnessed {
    dev: SimDevice,
    old: u64,
    odd: bool,
    new_visible: bool,
    counts: std::rc::Rc<std::cell::Cell<[u32; 2]>>,
}
impl Witnessed {
    fn observe(&self) -> Result<()> {
        let reader = Engine::mount_current(ReadSide(&self.dev), IDS, Mode::ReadOnly)?;
        assert_eq!(reader.generation(), self.old + u64::from(self.new_visible));
        signature(&reader, self.new_visible, self.odd)?;
        let mut n = self.counts.get();
        n[usize::from(self.new_visible)] += 1;
        self.counts.set(n);
        Ok(())
    }
}
impl Device for Witnessed {
    fn blocks(&self) -> u64 {
        self.dev.blocks()
    }
    fn read(&self, b: u64) -> Result<novafs::Block> {
        self.dev.read(b)
    }
    fn write(&mut self, b: u64, p: &novafs::Block) -> Result<()> {
        self.observe()?;
        self.dev.write(b, p)?;
        if b < 2 {
            assert_eq!(b, (self.old + 1) % 2);
            assert!(!self.new_visible);
            self.new_visible = true;
        }
        self.observe()
    }
    fn flush(&mut self) -> Result<()> {
        self.observe()?;
        self.dev.flush()?;
        self.observe()
    }
}

#[test]
fn independent_reader_at_every_visible_write_and_barrier() -> Result<()> {
    for sector in [512, 4096] {
        for odd in [false, true] {
            let src = fixture(sector, odd)?;
            let old = Engine::mount_current(src.device(), IDS, Mode::ReadOnly)?.generation();
            let counts = std::rc::Rc::new(std::cell::Cell::new([0, 0]));
            let dev = Witnessed {
                dev: src.device(),
                old,
                odd,
                new_visible: false,
                counts: counts.clone(),
            };
            let mut fs = Engine::mount_current(dev, IDS, Mode::ReadWrite)?;
            fs.set_clock(Arc::new(Fixed));
            let mut writer = BatchWriter::new(&mut fs)?;
            let mut batch = plan(&writer)?;
            let pre = counts.get();
            writer.commit(&mut batch)?;
            let [before, after] = counts.get();
            assert!(before > pre[0]);
            assert_eq!(after, 3); // anchor completion, before F2, after F2
            println!(
                "T2_VISIBLE {}",
                serde_json::json!({"sector":sector,"slot":(old+1)%2,
                "old_reads":before-pre[0],"new_reads":after,"mixed_reads":0})
            );
        }
    }
    Ok(())
}

#[test]
fn sweep_private_page_budget_without_leaks() -> Result<()> {
    for sector in [512, 4096] {
        let src = fixture(sector, false)?;
        let (mut fs, c) = mount(&src)?;
        let baseline = fs.accounting()?;
        c.trace(None, None);
        let mut smallest = None;
        for pages in 0..=64 {
            fs.set_staging_budget(pages * 4096);
            let writer = BatchWriter::new(&mut fs)?;
            match plan(&writer) {
                Err(Error::NoMemory) => assert!(smallest.is_none()),
                Ok(mut tx) => {
                    smallest.get_or_insert(pages);
                    assert!(tx.cost().data_blocks + tx.cost().metadata_blocks <= pages as u64);
                    tx.abort()?;
                }
                Err(error) => return Err(error),
            }
            assert_eq!(fs.accounting()?, baseline);
            assert!(c.events().is_empty());
        }
        let smallest = smallest.expect("full historical staging budget");
        assert!(smallest > 1);
        assert_eq!(src.bytes()?, c.snapshot().bytes()?);
        println!(
            "T2_BUDGET {}",
            serde_json::json!({"sector":sector,"limits_exercised":65,
            "first_admitted_pages":smallest,"refused_limits":smallest,"unchanged_image":true})
        );
    }
    Ok(())
}
