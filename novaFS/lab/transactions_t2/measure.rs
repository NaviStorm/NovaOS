// SPDX-License-Identifier: MPL-2.0
//! Single-threaded host instrumentation on unnamed disposable regular files.
#[allow(dead_code)]
#[path = "../heap_meter.rs"]
mod heap_meter;

use novafs::device::FileImage;
use novafs::time::Atime;
use novafs::{Batch, BatchOp, BatchTarget, BatchWriter, Block, Device, Engine, Error, Ids, Result};
use serde_json::{Value, json};
use std::cell::Cell;
use std::rc::Rc;
use std::sync::atomic::Ordering::Relaxed;
use std::time::Instant;

#[derive(Default, Clone, Copy, PartialEq, Eq, Debug)]
struct Counters {
    reads: u64,
    writes: u64,
    flushes: u64,
}

impl Counters {
    fn difference(self, before: Self) -> [u64; 3] {
        [
            self.reads - before.reads,
            self.writes - before.writes,
            self.flushes - before.flushes,
        ]
    }
}

// This adapter wraps only an ordinary FileImage and exposes the standalone Device contract.
struct Counted {
    file: FileImage,
    counts: Rc<Cell<Counters>>,
}

impl Device for Counted {
    fn blocks(&self) -> u64 {
        self.file.blocks()
    }
    fn read(&self, b: u64) -> Result<Block> {
        let mut c = self.counts.get();
        c.reads += 1;
        self.counts.set(c);
        self.file.read(b)
    }
    fn write(&mut self, b: u64, page: &Block) -> Result<()> {
        let mut c = self.counts.get();
        c.writes += 1;
        self.counts.set(c);
        self.file.write(b, page)
    }
    fn flush(&mut self) -> Result<()> {
        let mut c = self.counts.get();
        c.flushes += 1;
        self.counts.set(c);
        self.file.flush()
    }
}

fn op<'a>(path: &'a str, bytes: &'a [u8]) -> BatchOp<'a> {
    BatchOp::Write {
        target: BatchTarget::Path(path),
        offset: 0,
        bytes,
    }
}

fn nanos(start: Instant) -> u64 {
    u64::try_from(start.elapsed().as_nanos()).unwrap()
}

fn measure(sector: u32, files: usize, cache: bool) -> Result<Value> {
    let counts = Rc::new(Cell::new(Counters::default()));
    let device = Counted {
        file: FileImage::create(512, sector)?,
        counts: counts.clone(),
    };
    let mut fs = Engine::format_p9(
        device,
        Ids {
            fs: [9; 16],
            lv: [14; 16],
        },
        Atime::No,
        None,
    )?;
    if !cache {
        fs.set_cache_budget(0)?;
    }
    let names = ["/a", "/b", "/c", "/d"];
    for name in names {
        fs.create(name)?;
    }
    let mut writer = BatchWriter::new(&mut fs)?;
    let abort_heap_delta = if cache {
        None
    } else {
        let base = writer.base();
        let data = [42; 4096];
        let ops: Vec<_> = names[..files].iter().map(|p| op(p, &data)).collect();
        let start = heap_meter::LIVE.load(Relaxed);
        let io = counts.get();
        for _ in 0..64 {
            let mut tx = writer.prepare(&base, &[], &ops)?;
            tx.abort()?;
        }
        let delta = heap_meter::LIVE.load(Relaxed) as i64 - start as i64;
        assert_eq!(delta, 0);
        assert_eq!(&counts.get().difference(io)[1..], &[0, 0]);
        Some(delta)
    };
    let mut samples = Vec::with_capacity(64);
    let mut conflicts = Vec::with_capacity(64);
    for i in 0..68u8 {
        let payload = [i + 1; 4096];
        let actions: Vec<_> = names[..files].iter().map(|p| op(p, &payload)).collect();
        let base = writer.base();
        let initial_io = counts.get();
        let initial_memory = heap_meter::LIVE.load(Relaxed);
        heap_meter::PHASE_PEAK.store(initial_memory, Relaxed);
        let start = Instant::now();
        let mut tx = writer.prepare(&base, &[], &actions)?;
        let prep_ns = nanos(start);
        let peak = heap_meter::PHASE_PEAK
            .load(Relaxed)
            .saturating_sub(initial_memory);
        let retained = heap_meter::LIVE.load(Relaxed) as i64 - initial_memory as i64;
        let before_commit = counts.get();
        let prep = before_commit.difference(initial_io);
        assert_eq!(&prep[1..], &[0, 0]);
        let blocks = tx.cost();
        assert_eq!(blocks.data_blocks, files as u64);
        let start = Instant::now();
        let head = writer.commit(&mut tx)?;
        let publish_ns = nanos(start);
        let publish = counts.get().difference(before_commit);
        assert_eq!(head.birth, base.receipt().birth + 1);
        assert_eq!(
            publish,
            [0, blocks.data_blocks + blocks.metadata_blocks + 1, 2]
        );
        if i >= 4 {
            samples.push(json!([
                prep_ns,
                publish_ns,
                peak,
                retained,
                prep[0],
                blocks.data_blocks,
                blocks.metadata_blocks,
                publish[1],
                publish[2]
            ]));
        }
        // A and B are disjoint. A real full-head conflict discards B without further device I/O.
        let base = writer.base();
        let stamp = [0xe0, i];
        let mut winner = writer.prepare(&base, &[], &[op("/a", &stamp)])?;
        let start = Instant::now();
        let mut loser = writer.prepare(&base, &[], &[op("/b", &stamp)])?;
        let wasted_ns = nanos(start);
        writer.commit(&mut winner)?;
        let pre = counts.get();
        let start = Instant::now();
        assert!(matches!(writer.commit(&mut loser), Err(Error::Busy)));
        let reject_ns = nanos(start);
        assert_eq!(counts.get(), pre);
        if i >= 4 {
            conflicts.push([wasted_ns, reject_ns]);
        }
    }
    Ok(
        json!({"sector":sector,"files":files,"cache":if cache {"default"} else {"disabled"},
             "payload_bytes":files*4096,"abort64_heap_delta":abort_heap_delta,"samples":samples,"conflict_ns":conflicts}),
    )
}

fn main() -> Result<()> {
    let mut groups = Vec::new();
    for sector in [512, 4096] {
        for cache in [false, true] {
            for files in [1, 2, 4] {
                groups.push(measure(sector, files, cache)?);
            }
        }
    }
    println!(
        "{}",
        json!({"arch":std::env::consts::ARCH,"batch_inline_bytes":size_of::<Batch>(),
         "writer_inline_bytes":size_of::<BatchWriter<'static,Counted>>(),
         "warmup":4,"repetitions":64,"sectors_are_emulated":true,"block_bytes":4096,
         "sample_columns":["prepare_ns","publish_ns","prepare_heap_peak_delta",
             "prepared_heap_live_delta","prepare_read_calls","data_blocks",
             "metadata_blocks","publish_write_calls","publish_flush_calls"],
         "conflict_columns":["discarded_prepare_ns","reject_ns"],"groups":groups})
    );
    Ok(())
}
