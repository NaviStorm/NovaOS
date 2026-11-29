// SPDX-License-Identifier: MPL-2.0
//! Portable P9 transactions on a temporary regular file. Run with experimental-transactions.
#[allow(dead_code)]
#[path="../lab/heap_meter.rs"] mod heap;
#[allow(dead_code)]
#[path="../lab/thread_clock.rs"] mod clock;
use novafs::{BatchOp, BatchTarget, BatchWriter, Engine, Ids, Mode, Result};
use novafs::{device::FileImage,time::Atime};
use std::sync::atomic::Ordering::Relaxed;
use std::time::Instant;
use serde_json::json;

fn measure(sector: u32) -> Result<()> {
    let ids=Ids{fs:[27;16],lv:[34;16]};
    let size=4<<20;
    let mut fs=Engine::format_p9(FileImage::create(4096,sector)?,ids,Atime::No,None)?;
    fs.create("/payload")?;
    fs.create("/marker")?;
    let payload:Vec<_>=(0..size).map(|i|(i^(i>>12)) as u8).collect();
    let ops=[BatchOp::Write{target:BatchTarget::Path("/payload"),offset:0,bytes:&payload},
             BatchOp::Write{target:BatchTarget::Path("/marker"),offset:0,bytes:b"ready"}];
    let (mut plan,base)={
        let writer=BatchWriter::new(&mut fs)?;
        let base=writer.base();
        let live=heap::LIVE.load(Relaxed);
        heap::PHASE_PEAK.store(live,Relaxed);
        let cpu=clock::thread_cpu_ns();
        let start=Instant::now();
        let plan=writer.prepare(&base,&[],&ops)?;
        let prepare=start.elapsed().as_nanos() as u64;
        let cpu_ns=clock::thread_cpu_ns().saturating_sub(cpu);
        let peak=heap::PHASE_PEAK.load(Relaxed).saturating_sub(live);
        let retained=heap::LIVE.load(Relaxed).saturating_sub(live);
        let cost=plan.cost();
        (plan,json!({"sector":sector,"bytes":size,"data_pages":cost.data_blocks,
            "metadata_pages":cost.metadata_blocks,"prepare_ns":prepare,"prepare_cpu_ns":cpu_ns,
            "heap_peak_increment_bytes":peak,"heap_retained_increment_bytes":retained}))
    };
    let mut report=base;
    let cpu=clock::thread_cpu_ns();
    let start=Instant::now();
    plan.publish_on(&mut fs)?;
    report["publish_ns"]=json!(start.elapsed().as_nanos() as u64);
    report["publish_cpu_ns"]=json!(clock::thread_cpu_ns().saturating_sub(cpu));
    let reader=Engine::mount_current(fs.unmount()?,ids,Mode::ReadOnly)?;
    reader.verify()?;
    let stat=reader.stat("/payload")?;
    assert_eq!(reader.verified_file(stat.id,stat.revision,size)?.as_slice(),payload);
    println!("{report}");
    Ok(())
}
fn main()->Result<()> {
    for sector in [512,4096] {measure(sector)?;}
    Ok(())
}
