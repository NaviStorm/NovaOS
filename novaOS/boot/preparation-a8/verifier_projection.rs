// SPDX-License-Identifier: MIT
//! Relecture indépendante de la projection du collecteur C par la garde réelle.
#[path = "apertures.rs"]
mod apertures;
use apertures::{Ressources, attribuer, plages};

fn main() {
    let fichier = std::env::args_os().nth(1).expect("projection EFI");
    let pci = std::fs::read(fichier).expect("lecture de la projection");
    let page = 0x218000;
    assert_eq!(plages(&pci).collect::<Vec<_>>(), vec![(page, 4096)]);
    let unites = [page, page + 4096];
    let mut pi = Vec::new();
    for adresse in unites {
        pi.extend_from_slice(&u64::to_le_bytes(adresse));
        pi.extend_from_slice(&4096u64.to_le_bytes());
    }
    let r = Ressources { faits_pi:None,
        pci: &pci, plateforme: &pi, interdits: &[], pi_complet: true,
        fixes: &[], ecam_reserve: false, pont: None,
    };
    assert_eq!(attribuer(page, &unites, r, None), Err("conflit BAR/fenetre PCI"));
    assert_eq!(attribuer(page + 4096, &unites, r, None), Ok("PI GCD"));
    let sans_pi = Ressources { plateforme: &[], pi_complet: false, ..r };
    assert!(attribuer(page + 4096, &unites, sans_pi, None).is_err());
    println!("projection EFI / garde noyau : recouvrement refuse, page disjointe avec PI admise, DMAR seule refusee");
}
