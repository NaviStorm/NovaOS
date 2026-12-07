// SPDX-License-Identifier: MIT
//! Adaptateur de banc du constructeur du noyau. Aucun accès aux registres.
#[allow(dead_code)]
#[path = "../../../kernel/src/hardware/physical_dma/tables.rs"]
mod tables;

use std::io::{self, Read, Write};
use tables::{Feuille, construire_traductions};

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let mut lines = input.lines();
    let numbers = |line: &str| -> Vec<u64> {
        line.split_whitespace()
            .map(|s| s.parse().unwrap())
            .collect()
    };
    let h = numbers(lines.next().unwrap());
    let [cap, bits, aw, did] = h[..] else {
        panic!("En-tête")
    };
    let frames = numbers(lines.next().unwrap());
    let did = u16::try_from(did).unwrap();
    let leaves = lines
        .map(|line| {
            let v = numbers(line);
            let [iova, cadre, droits] = v[..] else {
                panic!("Feuille")
            };
            Feuille {
                did,
                iova,
                cadre,
                droits: u8::try_from(droits).unwrap(),
            }
        })
        .collect::<Vec<_>>();
    let words = construire_traductions(
        cap,
        bits.try_into().unwrap(),
        aw.try_into().unwrap(),
        did,
        &frames,
        &leaves,
    )
    .unwrap();
    let mut out = io::BufWriter::new(io::stdout().lock());
    for word in words {
        out.write_all(&word.to_le_bytes()).unwrap();
    }
    out.flush().unwrap();
}
