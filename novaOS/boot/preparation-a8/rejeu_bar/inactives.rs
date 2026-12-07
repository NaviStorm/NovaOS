// SPDX-License-Identifier: MIT
//! Entrées synthétiques du lecteur de production, sans port ni accès matériel.
use super::{
    fonction,
    rapport::natives::{bar::Etat, *},
};
use std::cell::{Cell, RefCell};

const A: Adresse = (0, 0, 168);
const BASE: u64 = 0x1_0040_3000;
const ID: u32 = 0xa0e88086;
type Page = [u32; 1024];

fn page(cmd: u32) -> Page {
    let mut p = [0; 1024];
    for (o, x) in [
        (0, ID),
        (4, 0x100000 | cmd),
        (8, 0x0c800020),
        (12, 0x800000),
        (16, 4),
        (52, 128),
        (128, 0x39001),
        (144, 0xf0140009),
        (152, 0x2101),
        (156, 0x24c1),
    ] {
        p[o / 4] = x;
    }
    p
}
fn plage(b: u64, n: u64, d: u8, source: u8, role: u8, off: u8) -> [u8; 32] {
    let mut x = [0; 32];
    x[..8].copy_from_slice(&b.to_le_bytes());
    x[8..16].copy_from_slice(&b.to_le_bytes());
    x[16..24].copy_from_slice(&n.to_le_bytes());
    x[27..31].copy_from_slice(&[d, source, role, off]);
    x
}
fn racine() -> [u8; 32] {
    plage(BASE & !0xffff, 65536, 0, 0, 4, 0)
}
fn titre() -> [u8; 32] {
    plage(BASE, 4096, A.2, 1, 1, 16)
}
fn scenario(
    plages: &[[u8; 32]],
    lire: impl Fn(usize) -> u32,
) -> Result<bar::Constat, &'static str> {
    let f = fonction(A.2, ID, 0x0c800020);
    let origines = plages.concat();
    let mut limites = vec![];
    for t in plages {
        limites.extend(&t[..8]);
        limites.extend(&t[16..24]);
    }
    let reg = Registre::lire(&origines, &limites, &[], &[f])?;
    let det = Cell::new(None);
    let mut resultat = None;
    let bilan = explorer(&[(0, 0, 0)], reg, &[f], |a| {
        if a != A {
            return Ok(None);
        }
        let v = observer_attribue(
            &lire,
            |_, _| {},
            Some(Some(&f)),
            &det,
            Some((a, reg)),
            &Cell::new(None),
        )?
        .unwrap();
        resultat = Some(v.constat(a, reg));
        Ok(Some(v))
    })?;
    let c = resultat.unwrap();
    if let Some((b, n)) = c.exclusion {
        assert!(reg.exclure(b, n).is_err());
        assert_eq!(bilan.incertitudes, 1);
    }
    Ok(c)
}

#[test]
fn matrice_mse_bme_titre() {
    for cmd in [0, 4, 2, 6] {
        let p = page(cmd);
        for titre_present in [false, true] {
            let t = [racine(), titre()];
            let r = scenario(&t[..1 + usize::from(titre_present)], |o| p[o / 4]);
            if cmd & 2 != 0 {
                assert_eq!(r.unwrap_err(), "BAR sans base | MSE actif");
            } else if !titre_present {
                assert_eq!(r.unwrap_err(), "BAR sans base | titre EFI absent");
            } else {
                let c = r.unwrap();
                assert_eq!(c.exclusion, Some((BASE, 4096)));
                assert_eq!(c.commande, cmd as u16);
                assert_eq!(
                    c.etats,
                    [
                        Etat::NonAssigne,
                        Etat::Suite,
                        Etat::Indetermine,
                        Etat::Indetermine,
                        Etat::NonImplemente,
                        Etat::NonImplemente
                    ]
                );
            }
            println!(
                "matrice I2C CMD={cmd:04x} titre={titre_present} poursuite_CPU={} droit_ajoute=0",
                r.is_ok()
            );
        }
    }
}
#[test]
fn assigne_secondaire_et_zero_nu() {
    let t = [racine(), titre()];
    for (cmd, etat) in [(0, Etat::AssigneInactif), (6, Etat::DecodagePermis)] {
        let mut p = page(cmd);
        p[4] = BASE as u32 | 4;
        p[5] = (BASE >> 32) as u32;
        let c = scenario(&t, |o| p[o / 4]).unwrap();
        assert_eq!((c.etats[0], c.exclusion), (etat, None));
    }
    let mut p = page(4);
    p[4] = 0;
    assert_eq!(
        scenario(&t, |o| p[o / 4]).unwrap_err(),
        "BAR0 Serial IO indetermine"
    );
    p[4] = 4;
    p[6] = (BASE + 4096) as u32 | 4;
    p[7] = 1;
    assert!(scenario(&t, |o| p[o / 4]).is_err());
    let mut t = t.to_vec();
    t.push(plage(BASE + 4096, 4096, A.2, 1, 1, 24));
    assert_eq!(
        scenario(&t, |o| p[o / 4]).unwrap().etats[2],
        Etat::AssigneInactif
    );
    p[6] = BASE as u32 | 4;
    assert!(scenario(&t, |o| p[o / 4]).is_err());
}

#[test]
fn collisions_et_translations() {
    let p = page(4);
    let mut traduction = racine();
    traduction[8] ^= 1;
    for t in [
        vec![titre()],
        vec![racine(), racine(), titre()],
        vec![traduction, titre()],
        vec![plage(BASE, 2048, 0, 0, 4, 0), titre()],
        vec![plage(BASE, 4096, 0, 0, 6, 0), titre()],
        vec![racine(), plage(BASE, 1024, A.2, 1, 1, 16)],
        vec![racine(), plage(BASE, 4096, A.2, 1, 6, 16)],
        vec![racine(), titre(), plage(BASE, 4096, A.2, 1, 1, 24)],
    ] {
        assert!(scenario(&t, |o| p[o / 4]).is_err());
    }
}

#[test]
fn stabilite_et_lectures_bornees() {
    let t = [racine(), titre()];
    let p = page(4);
    let lus = RefCell::new(vec![]);
    scenario(&t, |o| {
        lus.borrow_mut().push(o);
        p[o / 4]
    })
    .unwrap();
    assert!(lus.borrow().iter().all(|o| matches!(
        *o,
        0 | 4 | 8 | 12 | 16 | 20 | 24 | 28 | 32 | 36 | 48 | 52 | 128 | 144 | 152 | 156
    )));
    for (o, x) in [
        (0, 1),
        (4, 4),
        (8, 1),
        (12, 0x800000),
        (16, 4096),
        (20, 1),
        (52, 4),
        (128, 0x9000),
        (144, 1),
        (152, 1),
        (156, 1),
    ] {
        let n = Cell::new(0);
        assert!(
            scenario(&t, |a| {
                let v = p[a / 4];
                if o == a {
                    n.set(n.get() + 1);
                    if n.get() > 1 {
                        return v ^ x;
                    }
                }
                v
            })
            .is_err(),
            "variation +{o:x}"
        );
        assert_eq!(n.get(), 2);
    }
    for (o, x) in [
        (0, 0xa0e98086),
        (8, 0x0c800021),
        (16, 12),
        (32, 4),
        (52, 0xb0),
        (128, 0x3b001),
        (144, 0xf0100009),
        (152, 0x2103),
        (156, u32::MAX),
    ] {
        assert!(
            scenario(&t, |a| {
                assert_ne!(a, 0xb0);
                if a == o { x } else { p[a / 4] }
            })
            .is_err(),
            "+{o:x}"
        );
    }
}
