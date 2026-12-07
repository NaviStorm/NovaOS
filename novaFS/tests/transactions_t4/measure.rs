// SPDX-License-Identifier: MPL-2.0
use super::*;
use novafs::device::FileImage;
use std::{cell::Cell, fs::File, rc::Rc, sync::atomic::Ordering::Relaxed, time::Instant};
#[path = "../../lab/thread_clock.rs"]
mod clock;
#[allow(dead_code)]
#[path = "../../lab/heap_meter.rs"]
mod heap;

struct ReadOnly {
    file: FileImage,
    reads: Rc<Cell<u64>>,
}
impl Device for ReadOnly {
    fn blocks(&self) -> u64 { self.file.blocks() }
    fn read(&self, block: u64) -> novafs::Result<novafs::Block> {
        self.reads.set(self.reads.get()+1);
        self.file.read(block)
    }
    fn write(&mut self, _: u64, _: &novafs::Block) -> novafs::Result<()> {
        panic!("recovery observation attempted a write")
    }
    fn flush(&mut self) -> novafs::Result<()> { panic!("recovery observation attempted a flush") }
}

#[test]
#[ignore = "run only from the exclusive host measurement slot"]
fn recovery_costs() {
    let root = PathBuf::from(std::env::var_os("T4_EVIDENCE").unwrap());
    let calibration = clock::calibrate();
    let mut cells = Vec::new();
    for sector in [512,4096] {
        for outcome in ["old","new","RecoveryRequired"] {
            let path = root.join(format!("crash-{sector}-0-{outcome}.raw"));
            for operation in ["mount","check_pair"] {
                let mut rows = Vec::with_capacity(128);
                for run in 0..132 {
                    let reads = Rc::new(Cell::new(0));
                    let file = File::open(&path).unwrap();
                    let blocks = file.metadata().unwrap().len()/4096;
                    let dev = ReadOnly { file:FileImage::from_file(file,blocks,sector).unwrap(), reads:reads.clone() };
                    let base = heap::LIVE.load(Relaxed);
                    heap::PHASE_PEAK.store(base,Relaxed);
                    let cpu = clock::thread_cpu_ns();
                    let start = Instant::now();
                    let valid = match operation {
                        "mount" => match Engine::mount_current(dev, IDS, Mode::ReadOnly) {
                            Ok(fs) => { std::hint::black_box(fs.receipt()); true }
                            Err(Error::Corrupt(_)) => false,
                            Err(e) => panic!("unexpected: {e:?}"),
                        },
                        _ => matches!(check_image(&dev,IDS).pair, PairStatus::Verified { .. }),
                    };
                    let wall = start.elapsed().as_nanos() as u64;
                    let cpu = clock::thread_cpu_ns()-cpu;
                    let peak = heap::PHASE_PEAK.load(Relaxed)-base;
                    assert_eq!(valid, outcome!="RecoveryRequired");
                    if run>=4 { rows.push([wall,cpu,peak as u64,reads.get()]); }
                }
                cells.push(serde_json::json!({"sector":sector,"view":outcome,"operation":operation,"samples":rows}));
            }
        }
    }
    let result = serde_json::json!({"schema":"novafs-t4-costs-1","clock":calibration,"warmup":4,
        "columns":["wall_ns","thread_cpu_ns","temporary_heap_bytes","block_reads"],"cells":cells});
    evidence("costs.json",&serde_json::to_vec(&result).unwrap());
}
