// SPDX-License-Identifier: MIT
//! Le vrai chien de garde avec un TSC pilotable et un seul BSP simulé.
#![allow(dead_code)]
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};

#[path = "../../kernel/src/live_smp.rs"]
mod live_smp;
use live_smp::{Stage, stage, watchdog};
#[cfg(not(r05_historique))]
use live_smp::inventaire;

// Coût moyen des alias sur 99d5bb00 et TSC historique du MSI. Horloge
// synthétique, une interruption avant chaque retrait. Le nombre de visites
// longues vient du rejeu PEG de 66832332.
const PAS: u64 = 2_304_004_928u64 * 3_392_417 / 996 / 1_000_000;
const LIMITE: u64 = 1 << 35;
const LONG: usize = 4998;

static TSC: AtomicU64 = AtomicU64::new(0);

mod hal {
    pub mod interrupts {
        pub struct Guard;
        impl Guard {
            pub fn new() -> Self {
                Self
            }
        }
    }
    pub mod timer {
        pub fn counter() -> u64 {
            crate::TSC.load(crate::Relaxed)
        }
    }
}
mod live_video {
    pub fn ids_apic() {}
    pub fn details(_: &str, _: u64, _: u64, _: u64, _: u64) {}
    pub fn refus(code: u8) {
        assert_eq!(code, 5);
    }
}
mod smp {
    pub fn index() -> usize {
        0
    }
    pub fn shutdown(motif: &str, _: core::fmt::Arguments<'_>) -> ! {
        std::panic::panic_any(motif.to_owned())
    }
}

fn exige_r05(f: impl FnOnce() + std::panic::UnwindSafe) {
    let e = std::panic::catch_unwind(f).expect_err("R05 attendu");
    assert_eq!(
        e.downcast_ref::<String>().map(String::as_str),
        Some("delai SMP")
    );
}

// Compiler ce même fichier dans les extractions antérieures avec
// --cfg r05_historique. Le test appelle le watchdog de la révision extraite.
#[cfg(r05_historique)]
#[test]
fn chemin_court_puis_expiration_au_retrait_4379() {
    stage(Stage::Bsp);
    for _ in 1..4379 {
        TSC.fetch_add(PAS, Relaxed);
        watchdog(false);
    }
    TSC.fetch_add(PAS, Relaxed);
    exige_r05(|| watchdog(false));
}

#[cfg(not(r05_historique))]
#[test]
fn inventaire_long_et_pannes_sans_prolongation() {
    stage(Stage::Bsp);
    for n in 1..=LONG {
        TSC.fetch_add(PAS, Relaxed);
        watchdog(false);
        inventaire::retrait(n);
        if n == 996 {
            assert_eq!(inventaire::ancien_seuil(), None);
        }
    }
    let premier = LIMITE.div_ceil(PAS);
    assert_eq!(
        inventaire::ancien_seuil(),
        Some((premier * PAS, premier - 1))
    );
    assert_eq!(inventaire::panne().0, LONG as u64);

    // Répéter ou reculer le numéro ne prouve aucun progrès.
    TSC.fetch_add(LIMITE - 1, Relaxed);
    inventaire::retrait(LONG);
    inventaire::retrait(1);
    watchdog(false);
    TSC.fetch_add(1, Relaxed);
    exige_r05(|| watchdog(false));

    // Même sans IRQ, une fin tardive ne rachète jamais l'intervalle expiré.
    stage(Stage::Bsp);
    TSC.fetch_add(LIMITE, Relaxed);
    exige_r05(|| inventaire::retrait(1));
    assert_eq!(inventaire::panne().0, 0);
    assert_eq!(inventaire::ancien_seuil(), None);

    // Passage du compteur par zéro, puis sortie du périmètre avant les AP.
    TSC.store(u64::MAX - 8, Relaxed);
    stage(Stage::Bsp);
    TSC.store(5, Relaxed);
    inventaire::retrait(1);
    assert_eq!(inventaire::panne(), (1, 14));
    stage(Stage::Launch);
    TSC.fetch_add(LIMITE - 1, Relaxed);
    inventaire::retrait(2);
    TSC.fetch_add(1, Relaxed);
    exige_r05(|| watchdog(false));
}
