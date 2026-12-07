// SPDX-License-Identifier: MPL-2.0
#![cfg(feature = "experimental-transactions")]
use novafs::device::{Event, Persistence, SimDevice};
use novafs::time::Atime;
use novafs::{
    BatchOp, BatchState, BatchTarget, BatchWriter, Device, Engine, Error, Ids, Kind, Mode, Result,
};
use std::time::Instant;

const IDS: Ids = Ids {
    fs: [41; 16],
    lv: [53; 16],
};
const SIZE: usize = 4 << 20;
fn program<'a>(data: &'a [u8]) -> [BatchOp<'a>; 3] {
    [
        BatchOp::Write {
            target: BatchTarget::Path("/one"),
            offset: 0,
            bytes: data,
        },
        BatchOp::Create {
            path: "/done",
            kind: Kind::File,
        },
        BatchOp::Write {
            target: BatchTarget::Path("/done"),
            offset: 0,
            bytes: b"finished",
        },
    ]
}
fn verify<D: Device>(fs: &Engine<D>, data: &[u8], new: bool) -> Result<()> {
    fs.verify()?;
    let f = fs.stat("/one")?;
    assert_eq!(f.size, if new { SIZE as u64 } else { 0 });
    if new {
        for (i, part) in data.chunks(65536).enumerate() {
            assert_eq!(fs.inspect_id(f.id, (i * 65536) as u64, part.len())?, part);
        }
        assert_eq!(fs.inspect_id(fs.stat("/done")?.id, 0, 32)?, b"finished");
    } else {
        assert!(matches!(fs.stat("/done"), Err(Error::NotFound)));
    }
    Ok(())
}
#[test]
fn four_mib_atomic_private_publication_and_power_cuts() -> Result<()> {
    let data: Vec<u8> = (0..SIZE)
        .map(|i| (i ^ (i >> 9) ^ (i >> 17)) as u8)
        .collect();
    for sector in [512, 4096] {
        let d = SimDevice::new(2304, sector)?;
        let c = d.control();
        let mut fs = Engine::format_p9(d, IDS, Atime::No, None)?;
        fs.create("/one")?;
        let snap = c.snapshot();
        let old = fs.receipt();
        let mut w = BatchWriter::new(&mut fs)?;
        c.trace(None, None);
        let begin = Instant::now();
        let mut plan = w.prepare(&w.base(), &[], &program(&data))?;
        let prep = begin.elapsed();
        let cost = plan.cost();
        assert_eq!(cost.data_blocks, 1025);
        assert!(c.events().is_empty());
        verify(
            &Engine::mount_current(c.snapshot().device(), IDS, Mode::ReadOnly)?,
            &data,
            false,
        )?;
        let begin = Instant::now();
        let new = w.commit(&mut plan)?;
        let publish = begin.elapsed();
        assert_eq!(new.birth, old.birth + 1);
        assert_eq!(w.commit(&mut plan)?, new);
        verify(
            &Engine::mount_current(c.snapshot().device(), IDS, Mode::ReadOnly)?,
            &data,
            true,
        )?;
        let slot = new.birth % 2;
        let events = c.events();
        let flushes = events
            .iter()
            .filter(|e| matches!(e, Event::FlushCompleted(_)))
            .count();
        let writes = events
            .iter()
            .filter(|e| matches!(e, Event::WriteSubmitted(_)))
            .count();
        assert_eq!(flushes, 2);
        assert_eq!(
            events
                .iter()
                .filter(|e| matches!(e, Event::WriteSubmitted(0 | 1)))
                .count(),
            1
        );
        println!(
            "T5_LARGE sector={sector} bytes={SIZE} data_pages={} metadata_pages={} writes={writes} flushes={flushes} prepare_us={} publish_us={}",
            cost.data_blocks,
            cost.metadata_blocks,
            prep.as_micros(),
            publish.as_micros()
        );
        for (event, persistence, expected) in [
            (Event::FlushCompleted(1), Persistence::None, Some(false)),
            (Event::BeforeWrite(slot), Persistence::None, Some(false)),
            (
                Event::WriteSubmitted(slot),
                Persistence::Prefix {
                    block: slot,
                    bytes: 80,
                },
                None,
            ),
            (
                Event::WriteSubmitted(slot),
                Persistence::Prefix {
                    block: slot,
                    bytes: 4096,
                },
                Some(true),
            ),
            (Event::FlushEffect(2), Persistence::None, Some(true)),
            (Event::FlushCompleted(2), Persistence::None, Some(true)),
        ] {
            let device = snap.device();
            let ctl = device.control();
            let mut fs = Engine::mount_current(device, IDS, Mode::ReadWrite)?;
            let mut writer = BatchWriter::new(&mut fs)?;
            let mut lot = writer.prepare(&writer.base(), &[], &program(&data))?;
            ctl.trace(Some(events.iter().position(|e| *e == event).unwrap()), None);
            assert!(writer.commit(&mut lot).is_err());
            if matches!(
                event,
                Event::BeforeWrite(_)
                    | Event::WriteSubmitted(_)
                    | Event::FlushEffect(2)
                    | Event::FlushCompleted(2)
            ) {
                assert_eq!(lot.state(), BatchState::Indeterminate);
            }
            ctl.power_cut(persistence)?;
            let reader = Engine::mount_current(ctl.snapshot().device(), IDS, Mode::ReadOnly);
            match expected {
                Some(new) => verify(&reader?, &data, new)?,
                None => assert!(matches!(reader, Err(Error::Corrupt(_)))),
            }
        }
    }
    Ok(())
}
#[test]
fn composed_stream_rejects_stale_sources_and_preserves_source() -> Result<()> {
    let d = SimDevice::new(4096, 4096)?;
    let mut fs = Engine::format_p9(d, IDS, Atime::No, None)?;
    fs.create("/src")?;
    for i in 0..64 {
        fs.write("/src", i * 65536, &[b'a'; 65536])?;
    }
    let src = fs.stat("/src")?;
    let old = fs.receipt();
    let root = fs.root_id();
    assert!(
        fs.publish_text_copy(root, "bad", src, 0..0, b"\r", SIZE + 1)
            .is_err()
    );
    assert_eq!(old, fs.receipt());
    assert!(
        fs.publish_text_copy(root, "bad", src, 0..0, b"X", SIZE)
            .is_err()
    );
    let new = fs.publish_text_copy(root, "out", src, 0..0, b"X", SIZE + 1)?;
    assert_eq!(new.birth, old.birth + 1);
    let out = fs.stat("/out")?;
    let content = fs.verified_file(out.id, out.revision, SIZE + 1)?;
    assert_eq!(content.len(), SIZE + 1);
    assert_eq!(content[0], b'X');
    assert!(content[1..].iter().all(|b| *b == b'a'));
    fs.write("/src", 0, b"B")?;
    assert!(matches!(
        fs.publish_text_copy(root, "stale", src, 0..1, b"C", SIZE + 1),
        Err(Error::Busy)
    ));
    assert!(matches!(fs.stat("/stale"), Err(Error::NotFound)));
    Ok(())
}

#[test]
fn admission_is_all_or_nothing_and_cannot_spend_the_unlink_reserve() -> Result<()> {
    for sector in [512,4096] {
        let d = SimDevice::new(384,sector)?;
        let ctl=d.control();
        let mut fs=Engine::format_p9(d,IDS,Atime::No,None)?;
        fs.reserve_directory_admission();
        assert_eq!(fs.accounting()?.admission_reserved,64);
        let root=fs.root_id();
        let record=[7;104];
        fs.mkdir("/occupied")?;
        let head=fs.receipt();
        assert!(fs.create_recorded_directory(root,"must-not-exist","occupied",&record).is_err());
        assert_eq!(fs.receipt(),head);
        assert!(matches!(fs.stat("/must-not-exist"),Err(Error::NotFound)));
        fs.create("/load")?;
        let page=[3;65536];
        let mut offset=0;
        loop {
            match fs.write("/load",offset,&page) {
                Ok(_) => { offset+=page.len() as u64; }
                Err(Error::NoSpace) => break,
                Err(e) => return Err(e),
            }
        }
        assert!(offset>0);
        let before=fs.accounting()?;
        assert_eq!(before.maintenance_reserved,128);
        let first=fs.receipt();
        fs.create_recorded_directory(root,"owner","command",&record)?;
        assert_eq!(first.birth+1,fs.receipt().birth);
        assert_eq!(fs.accounting()?.maintenance_reserved,128);
        fs.unlink("/load")?;
        fs.collect()?;
        fs.create("/recovered")?;
        let reader=Engine::mount_current(ctl.snapshot().device(),IDS,Mode::ReadOnly)?;
        reader.verify()?;
        assert_eq!(reader.inspect_id(reader.stat("/owner")?.id,0,104)?,record);
        assert!(matches!(reader.stat("/load"),Err(Error::NotFound)));
        assert!(reader.stat("/recovered").is_ok());
    }
    Ok(())
}

#[test]
fn retained_plan_binds_the_mount_head_and_admission_policy() -> Result<()> {
    let d=SimDevice::new(384,4096)?;
    let ctl=d.control();
    let mut fs=Engine::format_p9(d,IDS,Atime::No,None)?;
    fs.create("/dst")?;
    let ops=[BatchOp::Write{target:BatchTarget::Path("/dst"),offset:0,bytes:b"staged"}];
    let mut plan={
        let writer=BatchWriter::new(&mut fs)?;
        writer.prepare(&writer.base(),&[],&ops)?
    };
    let mut clone=Engine::mount_current(ctl.snapshot().device(),IDS,Mode::ReadWrite)?;
    { let _=BatchWriter::new(&mut clone)?; }
    assert!(matches!(plan.publish_on(&mut clone),Err(Error::Invalid(_))));
    let head=fs.receipt();
    fs.set_staging_budget(4096);
    assert!(matches!(plan.publish_on(&mut fs),Err(Error::Busy)));
    assert_eq!(plan.state(),BatchState::Conflict);
    assert_eq!(fs.receipt(),head);
    let w=BatchWriter::new(&mut fs)?;
    assert!(matches!(w.prepare(&w.base(),&[],&ops),Err(Error::NoMemory)));
    assert_eq!(clone.stat("/dst")?.size,0);
    Ok(())
}

/// A non-power-of-two window splits extents. Empty pages must overwrite a
/// preexisting destination and a privately modified source must never use
/// the bytes still visible to an independent reader.
#[test]
fn grouped_copy_crosses_extents_holes_and_reads_its_own_write() -> Result<()> {
    use std::cell::Cell;
    struct Grouped {
        disk: SimDevice,
        groups: Cell<usize>,
    }
    impl Device for Grouped {
        fn blocks(&self) -> u64 { self.disk.blocks() }
        fn read(&self, n: u64) -> Result<novafs::Block> { self.disk.read(n) }
        fn write(&mut self, n: u64, p: &novafs::Block) -> Result<()> { self.disk.write(n, p) }
        fn flush(&mut self) -> Result<()> { self.disk.flush() }
        fn group_pages(&self) -> usize { 13 }
        fn read_group(&self, lbas: &[u64], out: &mut [novafs::Block]) -> Result<()> {
            assert!(lbas.len() <= self.group_pages());
            self.groups.set(self.groups.get() + 1);
            self.disk.read_group(lbas, out)
        }
    }
    let length = 65 * 4096 + 29;
    let mut expected = vec![0; length];
    let dev = Grouped { disk: SimDevice::new(1024, 512)?, groups: Cell::new(0) };
    let mut fs = Engine::format_p9(dev, IDS, Atime::No, None)?;
    fs.create("/source")?;
    fs.create("/destination")?;
    for (offset, size) in [(101, 47_815), (65_020, 41_004), (length - 5099, 5099)] {
        expected[offset..offset + size].fill((offset % 251) as u8);
        fs.write("/source", offset as u64, &expected[offset..offset + size])?;
    }
    for start in (0..length + 5).step_by(65536) {
        let size = (length + 5 - start).min(65536);
        fs.write("/destination", start as u64, &vec![0x5a; size])?;
    }
    let op = BatchOp::CopyFrom {
        source: BatchTarget::Path("/source"), target: BatchTarget::Path("/destination"),
        source_at: 0, dest_at: 5, length: length as u64,
    };
    let mut writer = BatchWriter::new(&mut fs)?;
    let mut first = writer.prepare(&writer.base(), &[], core::slice::from_ref(&op))?;
    writer.commit(&mut first)?;
    let assert_bytes = |fs: &Engine<Grouped>, expected: &[u8]| -> Result<()> {
        let id = fs.stat("/destination")?.id;
        assert_eq!(fs.inspect_id(id, 0, 5)?, [0x5a; 5]);
        for (n, bytes) in expected.chunks(65536).enumerate() {
            assert_eq!(fs.inspect_id(id, 5 + (n * 65536) as u64, bytes.len())?, bytes);
        }
        Ok(())
    };
    assert_bytes(&fs, &expected)?;
    let mut writer = BatchWriter::new(&mut fs)?;
    let change = BatchOp::Write {
        target: BatchTarget::Path("/source"), offset: 130_011, bytes: b"private",
    };
    let mut second = writer.prepare(&writer.base(), &[], &[change, op])?;
    writer.commit(&mut second)?;
    expected[130_011..130_018].copy_from_slice(b"private");
    assert_bytes(&fs, &expected)?;
    fs.verify()?;
    assert!(fs.unmount()?.groups.into_inner() >= 3);
    Ok(())
}
