// SPDX-License-Identifier: MIT
//! Témoin de blocs en mémoire. Aucun argument de périphérique, aucun fichier ouvert en écriture.
extern crate alloc;
#[allow(dead_code)]
#[path = "../live-6c/courtier.rs"]
mod courtier;
mod depot;
use courtier::{Origine, Plage, Refus, Transport};
use depot::{CAPACITES, Fichiers, Reservation};
use std::cell::RefCell;
use std::rc::Rc;

#[derive(Default)]
struct Etat {
    blocs: Vec<u8>,
    commandes: Vec<(u64, u64)>,
    panne: Option<(usize, Phase)>,
    revoque: bool,
}
#[derive(Clone, Copy, PartialEq, Eq)]
enum Phase {
    Ecriture,
    Flush,
    Relecture,
    Retrait,
}

struct Temoin(Rc<RefCell<Etat>>, Origine);

impl Transport for Temoin {
    fn identite_verrouillee(&self) -> Result<Origine, Refus> {
        Ok(self.1)
    }
    fn verifier_domaine_et_prets(&self, _: &Origine) -> Result<(), Refus> {
        if self.0.borrow().revoque {
            Err(Refus::SansBail)
        } else {
            Ok(())
        }
    }
    fn reservation_novalogs_exclusive(&mut self) -> Result<(Plage, [Plage; 3]), Refus> {
        panic!("le chemin v2 ne consomme jamais la réservation 6C")
    }
    fn ecrire_flush_relire(&mut self, _: &Origine, p: Plage, b: &[u8]) -> Result<(), Refus> {
        let mut s = self.0.borrow_mut();
        let phase = s
            .panne
            .filter(|(i, _)| *i == s.commandes.len())
            .map(|(_, f)| f);
        s.commandes.push((p.lba, p.blocs));
        if phase == Some(Phase::Ecriture) {
            return Err(Refus::Quarantaine);
        }
        let a = p.lba as usize * 512;
        assert_eq!(b.len() as u64, p.blocs * 512);
        s.blocs[a..a + b.len()].copy_from_slice(b);
        if matches!(phase, Some(Phase::Flush | Phase::Relecture)) {
            return Err(Refus::Quarantaine);
        }
        assert_eq!(&s.blocs[a..a + b.len()], b);
        if phase == Some(Phase::Retrait) {
            s.revoque = true;
        }
        Ok(())
    }
}

fn support() -> (Rc<RefCell<Etat>>, Reservation) {
    let n: u64 = CAPACITES.iter().sum();
    let origine = Origine {
        epoque: [0x12; 16],
        incarnation: 1,
        generation: 1,
        segment: 0,
        rid: 0x38,
        domaine: 4,
        route: 0,
        port: 1,
        slot: 1,
        lun: 0,
        taille_bloc: 512,
        blocs: n + 20,
    };
    let mut debut = 10;
    let fichiers = CAPACITES.map(|blocs| {
        let lba = debut;
        debut += blocs;
        Plage { lba, blocs }
    });
    let mut disque = vec![0x71; origine.blocs as usize * 512];
    disque[10 * 512..debut as usize * 512].fill(0);
    (
        Rc::new(RefCell::new(Etat {
            blocs: disque,
            ..Etat::default()
        })),
        Reservation {
            origine,
            numero: 1,
            fichiers,
            partition: Plage { lba: 10, blocs: n },
        },
    )
}

fn charges(brut: &[u8]) -> Fichiers<'_> {
    Fichiers {
        rapport: br#"{"session":"12121212121212121212121212121212"}"#,
        journal: "Diagnostic synthétique\n".as_bytes(),
        collecte: brut,
    }
}

#[test]
fn secteur_final_et_comparaison_integrale() {
    let (etat, r) = support();
    let zones = r.fichiers;
    let origine = r.origine;
    let brut = vec![0x92; 14266];
    let b = etat.borrow().blocs.clone();
    let resultat =
        depot::publier(&mut Temoin(etat.clone(), origine), r, charges(&brut), 20).unwrap();
    let s = etat.borrow();
    assert_eq!(resultat.transferts, 11);
    assert!(resultat.octets > brut.len());
    assert_eq!(s.commandes.last(), Some(&(zones[4].lba, 1)));
    let mut temoin = b;
    for &(lba, n) in &s.commandes {
        assert!(
            zones
                .iter()
                .any(|z| lba >= z.lba && lba + n <= z.lba + z.blocs)
        );
        let plage = lba as usize * 512..(lba + n) as usize * 512;
        temoin[plage.clone()].copy_from_slice(&s.blocs[plage]);
    }
    assert_eq!(temoin, s.blocs);
    let pos = zones[2].lba as usize * 512;
    assert_eq!(&s.blocs[pos..pos + brut.len()], brut);
}

#[test]
fn refus_avant_premier_secteur() {
    for cas in 0..8 {
        let (etat, mut r) = support();
        let mut o = r.origine;
        let mut budget = 32;
        let mut n = 16;
        match cas {
            0 => o.incarnation += 1,
            1 => o.port += 1,
            2 => r.fichiers[1] = r.fichiers[0],
            3 => r.fichiers[4].lba = r.origine.blocs,
            4 => r.fichiers[2].lba = u64::MAX,
            5 => etat.borrow_mut().revoque = true,
            6 => budget = 3,
            _ => n = CAPACITES[2] as usize * 512 + 1,
        }
        let avant = etat.borrow().blocs.clone();
        let mut t = Temoin(etat.clone(), o);
        assert!(depot::publier(&mut t, r, charges(&vec![1; n]), budget).is_err());
        assert_eq!(etat.borrow().blocs, avant);
        assert!(etat.borrow().commandes.is_empty());
    }
}

#[test]
fn arret_apres_panne_et_marqueur_dernier() {
    for index in 0..5 {
        for phase in [
            Phase::Ecriture,
            Phase::Flush,
            Phase::Relecture,
            Phase::Retrait,
        ] {
            let (etat, r) = support();
            let sceau = r.fichiers[4];
            let mut t = Temoin(etat.clone(), r.origine);
            etat.borrow_mut().panne = Some((index, phase));
            assert!(depot::publier(&mut t, r, charges(b"collecte"), 20).is_err());
            let e = etat.borrow();
            assert_eq!(e.commandes.len(), index + 1);
            if index < 4 || phase == Phase::Ecriture {
                assert!(
                    e.blocs[sceau.lba as usize * 512..(sceau.lba + 1) as usize * 512]
                        .iter()
                        .all(|&b| b == 0)
                );
            }
        }
    }
}

/// Génère les commandes du même producteur Rust pour la contrelecture indépendante Python.
/// Utiliser --ignored --nocapture. L'entrée est une collecte publique du banc.
#[test]
#[ignore]
fn trace_de_publication() {
    let source = std::env::var("NOVALOGS_FIXTURE").expect("collecte de laboratoire");
    let brut = std::fs::read(source).unwrap();
    let (etat, mut r) = support();
    r.numero = std::env::var("NOVALOGS_SLOT").unwrap().parse().unwrap();
    r.origine.epoque = [r.numero as u8; 16];
    let origine = r.origine;
    let rapport = format!(
        "{{\"schema\":\"temoin-synthetique\",\"session\":\"{}\"}}",
        depot::session(&origine)
    );
    let f = Fichiers {
        rapport: rapport.as_bytes(),
        journal: "Diagnostic synthétique\n".as_bytes(),
        collecte: &brut,
    };
    let resultat = depot::publier(&mut Temoin(etat.clone(), origine), r, f, usize::MAX).unwrap();
    let s = etat.borrow();
    for &(lba, n) in &s.commandes {
        let data = &s.blocs[lba as usize * 512..(lba + n) as usize * 512];
        print!("WRITE {} ", lba - 10);
        for b in data {
            print!("{b:02x}");
        }
        println!();
    }
    println!("OCTETS {}", resultat.octets);
}
