// SPDX-License-Identifier: MIT
// Inclus par horloge.py après le bus du banc et l'horloge contrôlée.
use hardware::acpi::Ecam;
use Portee::*;
include!("fixture.rs");

static N: AtomicU64 = AtomicU64::new(0);
static COUT: AtomicU64 = AtomicU64::new(0);

fn parcours() -> usize {
    let u = CouvertureDeclaree { unites: UNITES.to_vec(), reservations: vec![] };
    let r = Ressources {
        pci: PCI, fixes: &[], plateforme: &[], pont: PONT, ecam_reserve: false,
        pi_complet: false, faits_pi: Some(&[]), interdits: &[],
    };
    heap::M.with_borrow_mut(|m| {
        let b = &mut m.space;
        b.ecam = ECAM.base;
        for f in FS {
            let p = b.ecam + (u64::from(f.bus) << 20) + (u64::from(f.devfn) << 12);
            b.secondaires.push(f.bus);
            b.pages.insert(p, Box::new(*page(p)));
        }
        let mch = PONT.unwrap().1 & !0x7fff;
        for p in UNITES.iter().copied().chain([mch + 0x5000]) {
            b.pages.insert(p, Box::new(*page(p)));
        }
    });
    let obs = mmio::Observation {
        traces: &mmio::Traces::default(), carte: CARTE, pas: 40, unites: &u,
        ecam: &[ECAM], ressources: Some(r), exclusions: &[], pairs: None,
        natif: Some(Registre::lire(ORIG, PCI, &[], FS).unwrap()), fonctions: FS,
    };
    let h = obs.pont(FS).unwrap();
    assert_eq!(obs.recenser(&h).unwrap_err(), "VSEC NVIDIA | effets et ressources GM107 non prouves");
    let d = obs.decodeurs_vtd(&h);
    let mut lot = [(0xfed91000, Err("absent")), (0xfed90000, Err("absent"))];
    obs.lot_drhd(Some(&h), d, &mut lot, |p| Ok(ROLES[UNITES.iter().position(|&a| a == p).unwrap()]));
    assert!(!obs.traces.doute.get());
    assert_eq!(obs.traces.retraits.get() as u64, N.load(Relaxed));
    lot.iter().filter(|(_, r)| r.is_ok()).count()
}

#[test]
fn comparaison() {
    let cas = std::env::var("CAS").unwrap();
    let isa = std::env::var("ISA").unwrap();
    for pas in [1, PAS] {
        N.store(0, Relaxed);
        TSC.store(0, Relaxed);
        COUT.store(pas, Relaxed);
        stage(Stage::Bsp);
        let resultat = std::panic::catch_unwind(parcours);
        let n = N.load(Relaxed);
        let cycles = TSC.load(Relaxed);
        if cas == "isole" && pas == PAS {
            let e = resultat.expect_err("R05 attendu");
            assert_eq!(e.downcast_ref::<String>().map(String::as_str), Some("delai SMP"));
            assert_eq!(n, LIMITE.div_ceil(PAS));
            println!("{isa} {cas} pas={pas} retraits={n} cycles={cycles} R05 delai SMP");
        } else {
            let lectures = resultat.unwrap();
            assert_eq!(n, if cas == "court" { 996 } else { 4999 });
            assert_eq!(lectures, if cas == "court" { 0 } else { 2 });
            println!("{isa} {cas} pas={pas} retraits={n} cycles={cycles} lectures={lectures}");
        }
    }
}
