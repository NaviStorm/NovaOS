// SPDX-License-Identifier: MIT
//! Rejeu sans périphérique. Entrée issue de la projection publique du même démarrage.
//! Aucune interprétation d'un pointeur, aucune substitution des champs manquants.
use novaos_vtd_multi::{
    ProfilUnite,
    reprise_native::{Echec, Registres, reprendre},
};
use std::io::{self, BufRead};

struct AucunAcces;
impl Registres for AucunAcces {
    fn d(&self, _: usize) -> u32 {
        panic!("lecture non couverte")
    }
    fn q(&self, _: usize) -> u64 {
        panic!("lecture non couverte")
    }
    fn pointer(&mut self, _: u64) {
        panic!("écriture")
    }
    fn charger(&mut self) {
        panic!("SRTP")
    }
    fn attendre_rtps(&self) -> bool {
        panic!("attente")
    }
}

fn main() {
    let mut n = 0;
    for ligne in io::stdin().lock().lines() {
        let ligne = ligne.unwrap();
        let v: Vec<_> = ligne.split_whitespace().collect();
        assert_eq!(v.len(), 7);
        let h = |i: usize| u64::from_str_radix(v[i].trim_start_matches("0x"), 16).unwrap();
        let p = ProfilUnite {
            version: h(2).try_into().unwrap(),
            cap: h(3),
            ecap: h(4),
        };
        let etat = h(5);
        let flags = h(6);
        let x = p.compatible(39, false);
        let x2 = p.compatible(39, true) && flags & 2 == 0;
        // Adresses fictives valides afin d'exercer le veto de continuité même
        // si l'ancien pointeur était connu. L'unité ne doit jamais être touchée.
        assert_eq!(
            reprendre(&mut AucunAcces, p, 0x1000, 0x2000, || false),
            Err(Echec::Refus)
        );
        println!(
            "{} {:08x} VER={:02x} GSTS={:08x} RTPS={} TES={} format39={} format39_x2_DMAR={} gel=absent acces=0",
            v[0],
            h(1),
            p.version,
            etat,
            etat >> 30 & 1,
            etat >> 31 & 1,
            x,
            x2
        );
        n += 1;
    }
    assert_eq!(n, 6)
}
