// SPDX-License-Identifier: MIT
// Rejoue exactement le cadrage et les modules du noyau sur une surface en mémoire.
extern crate alloc;
#[path = "../../kernel/src/console/optique.rs"]
mod optique;
use std::{fs, hint::black_box, path::Path, time::Instant};
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let data = fs::read(&args[1]).unwrap();
    let dir = Path::new(&args[2]);
    let w: usize = args[3].parse().unwrap();
    let h: usize = args[4].parse().unwrap();
    let brut = args[5] == "brut";
    if let Err(e) = optique::Plan::nouveau(&data, brut, w, h) {
        println!("REFUS {e}");
        return;
    }
    let t = Instant::now();
    for _ in 0..100 {
        black_box(optique::Plan::nouveau(black_box(&data), brut, w, h).unwrap());
    }
    let compression = t.elapsed().as_nanos() / 100;
    let plan = optique::Plan::nouveau(&data, brut, w, h).unwrap();
    let mut img = vec![255u8; w * h];
    let x = (w - plan.cote * plan.colonnes) / 2;
    let y = (h - plan.cote * plan.total.div_ceil(plan.colonnes)) / 2;
    let t = Instant::now();
    plan.dessiner(|a, b, p| {
        for ligne in y + b..y + b + p {
            let deb = ligne * w + x + a;
            img[deb..deb + p].fill(0);
        }
    })
    .unwrap();
    let rendu = t.elapsed().as_nanos();
    let sauver = |nom: String, w: usize, h: usize, pixels: &[u8]| {
        let mut b = format!("P5\n{w} {h}\n255\n").into_bytes();
        b.extend_from_slice(pixels);
        fs::write(dir.join(nom), b).unwrap();
    };
    sauver("planche.pgm".into(), w, h, &img);
    for i in 0..plan.total {
        let mut tuile = vec![];
        let u = x + i % plan.colonnes * plan.cote;
        let v = y + i / plan.colonnes * plan.cote;
        for r in v..v + plan.cote {
            tuile.extend_from_slice(&img[r * w + u..r * w + u + plan.cote]);
        }
        sauver(format!("tuile-{i:04}.pgm"), plan.cote, plan.cote, &tuile);
    }
    fs::write(dir.join("flux"), plan.flux()).unwrap();
    println!(
        "{} {} {} {} {} {} {}",
        plan.compresse() as u8,
        plan.flux().len(),
        plan.total,
        plan.pas,
        plan.colonnes,
        compression,
        rendu
    );
    assert!(optique::Plan::nouveau(&data, brut, 100, 100).is_err());
    assert!(optique::Plan::nouveau(&vec![0; (1 << 20) + 17], false, w, h).is_err());
}
