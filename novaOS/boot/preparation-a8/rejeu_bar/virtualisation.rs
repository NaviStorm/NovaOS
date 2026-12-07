// SPDX-License-Identifier: MIT
//! Corps et chaîne synthétiques. Le seul mot étendu mesuré est 00010010 à +320.
use super::rapport::natives::{sriov::*, *};
use std::cell::Cell;

fn page() -> [u32; 1024] {
    let mut m = [0; 1024];
    for (o, x) in [
        (0, 0x9a498086),
        (4, 1 << 20),
        (52, 64),
        (64, 0x20010),
        (256, 0x32010001),
        (0x320, 0x10010),
        (0x32c, 0x40004),
        (0x330, 2),
        (0x334, 0x20010),
        (0x338, 0x12340000),
        (0x33c, 3),
        (0x340, 1),
    ] {
        m[o / 4] = x;
    }
    m
}
fn lire(l: impl Fn(usize) -> u32) -> (Result<Option<Vue>, &'static str>, Option<Releve>) {
    let vf = Cell::new(None);
    // Une exclusion de racine réelle du modèle donne le contexte RID.
    let mut titre = [0u8; 32];
    titre[2] = 0x90;
    titre[10] = 0x90;
    titre[18] = 1;
    let mut ex = [0u8; 16];
    ex[2] = 0x90;
    ex[10] = 1;
    let registre = Registre::lire(&titre, &ex, &[], &[]).unwrap();
    let v = observer_attribue(
        l,
        |_, _| {},
        None,
        &Cell::new(None),
        Some(((0, 0, 16), registre)),
        &vf,
    );
    (v, vf.get())
}
fn essai(p: &[u32; 1024]) -> (Result<Option<Vue>, &'static str>, Option<Releve>) {
    lire(|o| p[o / 4])
}
fn rebar(p: &mut [u32; 1024]) {
    p[0x100 / 4] = 0x32010024;
    p[0x104 / 4] = 16;
    p[0x108 / 4] = 32;
    p[0x344 / 4] = 0x02000004;
    p[0x348 / 4] = 2;
}
#[test]
fn vf_inactives_avec_num_programme_et_bar64() {
    let mut m = page();
    rebar(&mut m);
    let (r, v) = essai(&m);
    r.unwrap();
    let v = v.unwrap();
    assert_eq!(v.etat, Etat::Inactives);
    assert_eq!(v.rid, Some((32, 34)));
    let p = v.plages[0].unwrap();
    assert!(p.large);
    assert_eq!((p.base, p.fin), (0x202000000, Some(0x202400000)));
    assert_eq!(v.plages[1], None);
    m[0x344 / 4] = 0x02000000;
    m[0x348 / 4] = 0;
    assert_eq!(
        essai(&m).1.unwrap().plages[0].unwrap().fin,
        Some(0x02400000)
    );
    // La position relative de VF ReBAR et SR-IOV n'a aucune signification.
    m[0x100 / 4] = 0x32010001;
    m[0x320 / 4] |= 0x18000000;
    m[0x180 / 4] = 0x10024;
    m[0x184 / 4] = 16;
    m[0x188 / 4] = 32;
    essai(&m).0.unwrap();
    let mut neutre = page();
    neutre[0x32c / 4..0x360 / 4].fill(0);
    assert_eq!(essai(&neutre).1.unwrap().etat, Etat::Inactives);
}
#[test]
fn refus_vf_et_ressources_concurrentes() {
    for (o, x, motif) in [
        (0x320, 0x20010, "version"),
        (0x328, 1, "sans MSE"),
        (0x328, 9, "non bornee"),
        (0x328, 8, "arme"),
        (0x328, 16, "ARI"),
        (0x328, 2, "migration"),
        (0x328, 65536, "migration"),
        (0x32c, 0x10002, "effectifs"),
        (0x330, 5, "effectifs"),
        (0x334, 1, "alias"),
        (0x334, 0x10000, "alias"),
        (0x334, 0xfffffff0, "RID"),
        (0x338, 0, "identite"),
        (0x340, 3, "pages"),
        (0x340, 4, "pages"),
        (0x344, 1, "IO"),
        (0x344, 0x1008, "alignement"),
        (0x358, 4, "paire"),
        (0x108, 33, "paire"),
        (0x108, 39, "index"),
        (0x108, 0x120, "taille"),
        (0x104, 0, "taille"),
        (0x320, 0x32410010, "chevauchement"),
        (0x33c, u32::MAX, "illisible"),
    ] {
        let mut p = page();
        rebar(&mut p);
        p[o / 4] = x;
        let (v, r) = essai(&p);
        let e = v.unwrap_err();
        assert!(e.contains(motif), "{o:x} {x:x} {e}");
        if let Some(r) = r {
            assert_ne!(r.etat, Etat::Inactives);
        }
        println!("SR-IOV negatif +{o:03x}={x:08x} {e}");
    }
    let mut p = page();
    rebar(&mut p);
    p[0x344 / 4] = 0xffe00000;
    assert!(essai(&p).0.unwrap_err().contains("debordement"));
    p[0x344 / 4] = 0x900000;
    assert!(essai(&p).0.unwrap_err().contains("exclusion"));
    // Tous les BAR sont bornés. Les routes des VF vivantes restent sans titre.
    for i in 0..6 {
        p[0x104 / 4 + 2 * i] = 16;
        p[0x108 / 4 + 2 * i] = if i == 0 { 192 } else { i as u32 };
        p[0x344 / 4 + i] = 0x10000000 + (i as u32) * 0x400000;
    }
    p[0x328 / 4] = 9;
    assert!(essai(&p).0.unwrap_err().contains("routes"));
    p[0x348 / 4] = p[0x344 / 4];
    assert!(essai(&p).0.unwrap_err().contains("chevauchement"));
}
#[test]
fn chaines_tronquees_et_decodeurs_opaques() {
    for (h, motif) in [
        (0x10023, "DVSEC"),
        (0x1002b, "Alternate Protocol"),
        (0x1000b, "VSEC"),
        (0x10011, "MR-IOV"),
        (0x10012, "Multicast"),
        (0x10123, "non attribuee"),
        (0x10024, "sans SR-IOV"),
    ] {
        let mut p = page();
        p[0x100 / 4] = h;
        p[0x104 / 4] = 0xc08086;
        p[0x108 / 4] = 32;
        assert!(essai(&p).0.unwrap_err().contains(motif));
    }
    for id in [0x10010, 0x10024, 0x10023] {
        let mut p = page();
        p[0x100 / 4] = 0xffc10001;
        p[1023] = id;
        assert!(essai(&p).0.is_err());
    }
    let mut p = page();
    p[0x320 / 4] = 0x40010010;
    p[0x400 / 4] = 0x10010;
    assert!(essai(&p).0.unwrap_err().contains("duplique"));
    p[0x400 / 4] = 0x10003;
    lire(|o| {
        assert!(!matches!(o, 0x404 | 0x408));
        p[o / 4]
    })
    .0
    .unwrap();
}
#[test]
fn instabilite_de_chaque_mot_vf() {
    for modifie in (0x320..0x360).step_by(4).chain([0x104, 0x108]) {
        let mut p = page();
        rebar(&mut p);
        let passe = Cell::new(0);
        let (r, v) = lire(|o| {
            if o == 0 {
                passe.set(passe.get() + 1);
            }
            p[o / 4] ^ u32::from(o == modifie && passe.get() == 2)
        });
        assert!(r.is_err(), "{modifie:x}");
        assert!(v.is_none_or(|v| v.etat == Etat::Indetermine));
    }
}
