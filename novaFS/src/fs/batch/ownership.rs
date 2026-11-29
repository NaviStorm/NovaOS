// SPDX-License-Identifier: MPL-2.0
use super::*;
use crate::device::{Event, SimDevice, SimSnapshot};
use crate::{Ids, Mode, time::Atime};
use alloc::collections::BTreeSet;

fn protected(image: &SimSnapshot, ids: Ids) -> Result<BTreeSet<u64>> {
    let mut pages = BTreeSet::from([0, 1]);
    for slot in 0..=1 {
        let view = Engine::salvage(image.device(), ids, slot)?;
        pages.insert(view.receipt().block);
        for family in Family::ALL {
            tree::walk(
                &view,
                view.manifest().roots[family.index()],
                family,
                |r| {
                    pages.insert(r.block);
                    Ok(())
                },
                |_, _| Ok(()),
            )?;
        }
        data_pages(&view, |b| {
            pages.insert(b);
            Ok(())
        })?;
    }
    Ok(pages)
}

#[test]
fn both_generations_excluded_until_release() -> Result<()> {
    for sector in [512, 4096] {
        let ids = Ids {
            fs: [22; 16],
            lv: [33; 16],
        };
        let d = SimDevice::new(256, sector)?;
        let c = d.control();
        let mut fs = Engine::format_p9(d, ids, Atime::No, None)?;
        fs.create("/a")?;
        fs.create("/b")?;
        let mut earlier = BTreeSet::new();
        let mut reuse = 0;
        for i in 1..=32 {
            let protected = protected(&c.snapshot(), ids)?;
            let mut w = BatchWriter::new(&mut fs)?;
            let payload = [i; 4096];
            let ops = [
                BatchOp::Write {
                    target: BatchTarget::Path("/a"),
                    offset: 0,
                    bytes: &payload,
                },
                BatchOp::Write {
                    target: BatchTarget::Path("/b"),
                    offset: 0,
                    bytes: &payload,
                },
            ];
            let mut lot = w.prepare(&w.base(), &[], &ops)?;
            c.trace(None, None);
            w.commit(&mut lot)?;
            let used: BTreeSet<u64> = c
                .events()
                .into_iter()
                .filter_map(|e| match e {
                    Event::WriteSubmitted(b) if b >= 2 => Some(b),
                    _ => None,
                })
                .collect();
            assert!(used.is_disjoint(&protected));
            reuse += used.intersection(&earlier).count();
            earlier.extend(used);
            let reader = Engine::mount_current(c.snapshot().device(), ids, Mode::ReadOnly)?;
            reader.verify()?;
            for path in ["/a", "/b"] {
                assert_eq!(reader.inspect_id(reader.stat(path)?.id, 0, 4096)?, payload);
            }
        }
        assert!(reuse > 0);
        println!(
            "T2_REUSE {}",
            serde_json::json!({"sector":sector,"cycles":32,
            "reused_addresses_across_commits":reuse,"protected_collisions":0})
        );
    }
    Ok(())
}
