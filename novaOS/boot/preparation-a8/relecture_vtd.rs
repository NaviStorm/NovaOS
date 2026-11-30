// SPDX-License-Identifier: MIT
//! Relecture native de cadres historiques sur les deux architectures hôtes.
#[path = "../../kernel/src/hardware/physical_dma/tables.rs"]
mod tables;
use std::{env, fs};
use tables::*;
fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    let raw = fs::read(&args[0]).unwrap();
    let read = |i: usize| args[i].parse::<u64>().unwrap();
    let root = read(1);
    let ctx: Vec<_> = args[6]
        .split(',')
        .map(|s| {
            let (rid, did) = s.split_once(':').unwrap();
            Contexte {
                rid: rid.parse().unwrap(),
                did: did.parse().unwrap(),
            }
        })
        .collect();
    let mut feuilles = Vec::new();
    for s in args[7].split(',') {
        let a: Vec<u64> = s.split(':').map(|x| x.parse().unwrap()).collect();
        feuilles.push(Feuille {
            did: a[0].try_into().unwrap(),
            iova: a[1],
            cadre: a[2],
            droits: a[3].try_into().unwrap(),
        });
    }
    let regs = || Registres {
        racine: root,
        bits_physiques: 48,
        version: read(2) as u32,
        cap: read(3),
        gsts: read(4) as u32,
    };
    let verifier_copie = |octets: &[u8], feuilles: &[Feuille], mode: u8| {
        let pages: Vec<_> = octets
            .chunks_exact(4096)
            .enumerate()
            .map(|(i, b)| Table {
                cadre: root + 4096 * i as u64,
                copie: b.try_into().unwrap(),
            })
            .collect();
        let mut r = regs();
        if mode == 1 {
            r.gsts = 0;
        }
        verifier(r, &pages, &ctx, feuilles)
    };
    assert_eq!(read(5), raw.len() as u64);
    assert_eq!(verifier_copie(&raw, &feuilles, 0), Ok(()));
    assert_eq!(verifier_copie(&raw, &feuilles, 1), Err(Erreur::Mode));
    let mut faux = feuilles.clone();
    faux[0].droits ^= 3;
    assert!(verifier_copie(&raw, &faux, 0).is_err());
    let mut faux = feuilles.clone();
    faux[0].cadre = root;
    assert_eq!(verifier_copie(&raw, &faux, 0), Err(Erreur::Permission));
    assert!(verifier_copie(&raw, &feuilles[1..], 0).is_err());
    let mut cycle = raw.clone();
    cycle[..8].copy_from_slice(&(root | 1).to_le_bytes());
    assert_eq!(
        verifier_copie(&cycle, &feuilles, 0),
        Err(Erreur::Provenance)
    );
    let mut inconnu = raw.clone();
    inconnu[..8].copy_from_slice(&(root + raw.len() as u64 | 1).to_le_bytes());
    assert_eq!(
        verifier_copie(&inconnu, &feuilles, 0),
        Err(Erreur::Provenance)
    );
    println!(
        "{} contextes, {} feuilles, {} pages de tables, 6 contre-épreuves refusées",
        ctx.len(),
        feuilles.len(),
        raw.len() / 4096
    );
}
