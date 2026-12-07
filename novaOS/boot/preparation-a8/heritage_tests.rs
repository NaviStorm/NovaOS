// SPDX-License-Identifier: MIT
//! Les seules données simulées sont les pages de tables du chargeur.
#[path = "../../kernel/src/memory/heritage.rs"]
mod heritage;
#[path = "../../kernel/src/arch/x86_64/feuille.rs"]
mod paging;
const PHYS_MASK: u64 = 0x0000_ffff_ffff_f000;
const OFFSET: u64 = 0xffff800000000000;
const HAUT: u64 = 1 << 32;
#[derive(Debug, Eq, PartialEq)]
enum Error {
    BootTable,
    Missing,
    Verification,
}
type Result<T> = std::result::Result<T, Error>;

fn lire(p: u64, taille: u64, absent: Option<usize>) -> Result<(u64, u64)> {
    let va = OFFSET + p;
    heritage::traduire(
        4096,
        va,
        |table, slot| {
            let niveau = table as usize / 4096 - 1;
            let decalage = [39, 30, 21, 12][niveau];
            assert_eq!(slot, ((va >> decalage) & 511) as usize);
            if Some(niveau) == absent {
                return Ok(0);
            }
            if taille == 1 << decalage {
                // PAT en bit 12 sur les grandes pages et en bit 7 sur PTE.
                Ok((p & !(taille - 1)) | 0x99 | if taille > 4096 { 4096 } else { 0 })
            } else {
                Ok(table + 4096 + 3)
            }
        },
        |_, _| true,
    )
}

#[test]
fn frontiere_trous_et_pages_partielles() {
    assert_eq!(OFFSET + HAUT, 0xffff800100000000);
    for taille in [4096, 2 << 20, 1 << 30] {
        for p in [
            HAUT - 4096,
            HAUT,
            HAUT + 4096,
            HAUT + taille - 4096,
            HAUT + taille,
        ] {
            assert_eq!(lire(p, taille, None), Ok((p, 0x98)));
        }
    }
    for niveau in 0..4 {
        assert_eq!(lire(HAUT, 4096, Some(niveau)), Err(Error::Missing));
    }
    let mut pages = std::collections::BTreeMap::new();
    let mut libre = 8192;
    for p in [HAUT - 4096, HAUT + 4096] {
        let mut table = 4096;
        for (niveau, i) in heritage::indices(OFFSET + p).into_iter().enumerate() {
            let e = pages.entry((table, i)).or_insert_with(|| {
                if niveau == 3 {
                    return p | 1;
                }
                libre += 4096;
                (libre - 4096) | 1
            });
            table = *e & PHYS_MASK;
        }
    }
    for p in [HAUT - 4096, HAUT, HAUT + 4096] {
        let resultat = heritage::traduire(
            4096,
            OFFSET + p,
            |t, i| Ok(pages.get(&(t, i)).copied().unwrap_or(0)),
            |_, _| true,
        );
        assert_eq!(
            resultat,
            if p == HAUT {
                Err(Error::Missing)
            } else {
                Ok((p, 0))
            }
        );
    }
    assert_eq!(
        heritage::traduire(4096, OFFSET, |_, _| Ok(3), |_, _| false),
        Err(Error::Verification)
    );
}
