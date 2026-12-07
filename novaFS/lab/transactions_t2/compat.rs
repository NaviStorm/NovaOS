// SPDX-License-Identifier: MPL-2.0
//! The historical build only compiles the fixture generator and independent reader.
#![allow(unexpected_cfgs)]
use novafs::device::SimDevice;
use novafs::time::{Atime, Clock, Timestamp};
use novafs::{Engine, Ids, Mode, PairStatus, check_image};
use std::io::{Read, Write};
use std::sync::Arc;

const BLOCKS: u64 = 256;
const IDS: Ids = Ids {
    fs: [39; 16],
    lv: [41; 16],
};

struct Fixed;
impl Clock for Fixed {
    fn now(&self) -> Timestamp {
        Timestamp::utc(900, 0).unwrap()
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if args.len() != 2 {
        return Err("usage: t2-compat emit|apply|old|new 512|4096".into());
    }
    let sector = args[1].parse()?;
    if args[0] == "emit" {
        let d = SimDevice::new(BLOCKS, sector)?;
        let ctl = d.control();
        let mut fs = Engine::format_p9(d, IDS, Atime::No, Some(Arc::new(Fixed)))?;
        for name in ["/a", "/b"] {
            fs.create(name)?;
            fs.write(name, 0, b"old")?;
        }
        fs.verify()?;
        std::io::stdout()
            .lock()
            .write_all(&ctl.snapshot().bytes()?)?;
        return Ok(());
    }
    let mut input = Vec::new();
    std::io::stdin()
        .lock()
        .take(BLOCKS * 4096 + 1)
        .read_to_end(&mut input)?;
    assert_eq!(input.len() as u64, BLOCKS * 4096);
    let d = SimDevice::from_bytes(&input, sector)?;
    assert!(matches!(
        check_image(&d, IDS).pair,
        PairStatus::Verified { .. }
    ));
    #[cfg(feature = "experimental-transactions")]
    if args[0] == "apply" {
        use novafs::{BatchOp, BatchTarget, BatchWriter};
        let ctl = d.control();
        let mut fs = Engine::mount_current(d, IDS, Mode::ReadWrite)?;
        fs.set_clock(Arc::new(Fixed));
        let mut w = BatchWriter::new(&mut fs)?;
        let base = w.base();
        let mut tx = w.prepare(
            &base,
            &[],
            &[
                BatchOp::Rename {
                    from: "/a",
                    to: "/c",
                },
                BatchOp::Write {
                    target: BatchTarget::Path("/c"),
                    offset: 0,
                    bytes: b"new",
                },
                BatchOp::Write {
                    target: BatchTarget::Path("/b"),
                    offset: 0,
                    bytes: b"two",
                },
            ],
        )?;
        assert_eq!(w.commit(&mut tx)?.birth, base.receipt().birth + 1);
        std::io::stdout()
            .lock()
            .write_all(&ctl.snapshot().bytes()?)?;
        return Ok(());
    }
    let new = match args[0].as_str() {
        "new" => true,
        "old" => false,
        _ => return Err("unknown profile".into()),
    };
    let fs = Engine::mount_current(d, IDS, Mode::ReadOnly)?;
    fs.verify()?;
    let mut names = fs.inspect_dir(fs.root_id(), None, 10)?;
    names.sort();
    assert_eq!(names, if new { ["b", "c"] } else { ["a", "b"] });
    for (path, bytes) in if new {
        [("/c", b"new"), ("/b", b"two")]
    } else {
        [("/a", b"old"), ("/b", b"old")]
    } {
        assert_eq!(fs.inspect_id(fs.stat(path)?.id, 0, 16)?, bytes);
    }
    println!(
        "{}",
        serde_json::json!({"generation":fs.generation(),"entries":names,"both_slots_verified":true})
    );
    Ok(())
}
