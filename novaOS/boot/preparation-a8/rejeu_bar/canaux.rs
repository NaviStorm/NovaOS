// SPDX-License-Identifier: MIT
//! Fonctions PCIe artificielles. Aucun registre matériel.
use super::rapport::natives::{Vue, decouvrir, observer};
use std::cell::Cell;
type Page = [u32; 1024];

fn page(h: u32) -> Page {
    let mut p = [0; 1024];
    p[0] = 0x12348086;
    p[1] = 1 << 20;
    p[13] = 64;
    p[16] = 0x20010;
    p[19] = 4 << 4; // largeur maximale x4
    p[64] = h;
    p
}
fn lire(p: &Page) -> Result<Vue, &'static str> {
    observer(|o| {
        assert!(o < 4096 && o % 4 == 0);
        p[o / 4]
    })?
    .ok_or("absent")
}
fn slot(a: &Page, b: Option<&Page>) -> Result<(), &'static str> {
    decouvrir(
        &[(0, 0, 0)],
        |(s, bus, d)| match (s, bus, d) {
            (0, 0, 0) => lire(a).map(Some),
            (0, 0, 1) => b.map(lire).transpose(),
            _ => Ok(None),
        },
        |_, _| Ok(()),
    )
    .map(|_| ())
}
fn vc(id: u32) -> Page {
    let mut p = page(0x10000 | id);
    p[69] = 0x80000001;
    p
}
fn table() -> Page {
    let mut p = vc(2);
    p[65] = 0x11 | 3 << 10;
    p[66] = 0x1000000b; // table VC +100, modes fixe, 32 et 128 phases
    p[67] = 2;
    p[68] = 0x18000021; // table de port +180, 256 phases x 8 bits
    p[69] |= 5 << 17;
    p[72] = 0x81000002;
    p[128] = 0x10101010;
    p
}
#[test]
fn ressources_et_negociation() {
    for n in 1..=8 {
        let mut p = vc(2);
        p[65] = n - 1;
        for i in 1..n {
            p[69 + 3 * i as usize] = (i << 24) | (1 << i) | 0x80000000;
        }
        let v = lire(&p).unwrap().canaux[0].unwrap();
        assert_eq!(u32::from(v.actifs), (1 << n) - 1);
        p[70 + 3 * (n - 1) as usize] = 2 << 16;
        assert_eq!(
            lire(&p).unwrap().canaux[0].unwrap().incertains,
            1 << (n - 1)
        );
        if n > 1 {
            p[70 + 3 * (n - 1) as usize] = 0;
            p[69 + 3 * (n - 1) as usize] = 0;
            assert_eq!(lire(&p).unwrap().canaux[0].unwrap().inactifs, 1 << (n - 1));
        }
    }
}
#[test]
fn tables_et_deplacements() {
    for bits in 0..4 {
        for (mode, phases) in [(1, 32), (2, 64), (3, 128), (4, 128), (5, 256)] {
            let mut p = table();
            p[65] = 0x11 | (bits << 10);
            p[68] = 0x18000001 | (1 << mode);
            p[69] = 0x80000001 | (mode << 17);
            let fin = 0x280 + phases * (1 << bits) / 8;
            let lus = Cell::new(0);
            let v = observer(|o| {
                if o >= 0x200 {
                    assert!((0x200..0x210).contains(&o) || (0x280..fin).contains(&o));
                    lus.set(lus.get() + 1);
                }
                p[o / 4]
            })
            .unwrap()
            .unwrap()
            .canaux[0]
                .unwrap();
            assert_eq!((v.actifs, v.tables, v.lues), (3, 2, 2));
            assert_eq!(lus.get(), 2 * (4 + (fin - 0x280) / 4));
            // Même désélectionnée, une table annoncée réserve son extension maximale.
            p[67] = 0;
            p[69] = 0x80000001;
            assert_eq!(lire(&p).unwrap().canaux[0].unwrap().lues, 0);
            p[64] |= 0x23c00000;
            assert!(lire(&p).is_err());
        }
    }
    // La base n'est alignée qu'à 4, le lien suivant revient en arrière.
    let mut p = page(0x18410003);
    p[97] = 0x12010002;
    p[98] = 0x11;
    p[99] = 0x04000003;
    p[100] = 2;
    p[102] = 0x80000001;
    p[72] = 0x10018;
    p[113] = 0; // +40 depuis 184
    let v = lire(&p).unwrap();
    assert_eq!(v.retour, Some((0x184, 0x120)));
    assert_eq!(v.canaux[0].unwrap().lues, 1);
    p[113] = 7;
    assert!(lire(&p).is_err());
}
#[test]
fn variantes_mfvc_et_fonction_zero() {
    let mut zero = vc(8);
    zero[3] = 1 << 23;
    let autre = vc(9);
    slot(&zero, None).unwrap();
    slot(&zero, Some(&autre)).unwrap();
    assert!(slot(&zero, Some(&vc(2))).is_err());
    assert!(slot(&zero, Some(&zero)).is_err());
    assert!(slot(&autre, None).is_err());
    zero[64] |= 0x18000000;
    zero[96] = 0x10009;
    zero[101] = 0x800000ff;
    slot(&zero, Some(&autre)).unwrap();
    zero[96] = 0x10002;
    assert!(slot(&zero, None).is_err());
    let mut mf = table();
    mf[64] = 0x10008;
    mf[3] = 1 << 23;
    assert_eq!(lire(&mf).unwrap().canaux[1].unwrap().lues, 2);
    mf[3] = 0;
    assert!(lire(&mf).is_err());
    for id in [2, 8, 9, 0x35] {
        let mut p = vc(id);
        p[3] = 1 << 23;
        for version in 0..16 {
            if version == 1 && id != 0x35 {
                continue;
            }
            p[64] = (version << 16) | id;
            assert!(lire(&p).is_err());
        }
    }
}
#[test]
fn refus_vc_sans_lecture_de_cible() {
    for (i, x) in [
        (64, 0x10010002),
        (64, 0x15310002),
        (64, 0x11810002),
        (64, 0x20010002),
        (64, 0x37c10002),
        (65, 0x21),
        (65, 0x111),
        (66, 3),
        (66, 0xff000009),
        (66, 0x01000003),
        (66, 0x18000003),
        (66, 0x10000040),
        (67, 4),
        (67, 1),
        (68, 0x1),
        (69, 0),
        (69, 0x810a0001),
        (70, 4 << 16),
        (72, 0x80000002),
        (72, 0x81000001),
        (128, 2),
        (128, u32::MAX),
    ] {
        let mut p = table();
        p[i] = x;
        let err = lire(&p).unwrap_err();
        println!("VC negatif +{:03x}={x:08x} {err}", 4 * i);
    }
    let mut p = table();
    // Lien vers un DSN dont le dernier mot empiète sur la table VC.
    p[64] |= 0x1f800000;
    p[126] = 0x10003;
    assert!(
        observer(|o| {
            assert!(o < 0x1fc);
            p[o / 4]
        })
        .is_err()
    );
    let mut p = page(0xfe810003);
    p[0xfe8 / 4] = 0x10002;
    assert!(lire(&p).is_err());
    let mut p = page(0xfe410003);
    p[0xfe4 / 4] = 0x10002;
    p[0xff8 / 4] = 0x80000001;
    lire(&p).unwrap();
    p[0xfe8 / 4] = 1;
    assert!(lire(&p).is_err());
}
#[test]
fn stabilite_geometrie_et_contenu() {
    let p = table();
    for index in (64..74).chain(128..132).chain(160..224) {
        let tour = Cell::new(0);
        assert!(
            observer(|o| {
                if o / 4 == index {
                    tour.set(tour.get() + 1);
                    if tour.get() == 2 {
                        return p[index] ^ 1;
                    }
                }
                p[o / 4]
            })
            .is_err(),
            "{index}"
        );
    }
    let n = Cell::new(0);
    assert!(
        observer(|o| {
            assert!(o < 0x200, "table lue apres changement de geometrie");
            if o == 0x108 {
                n.set(n.get() + 1);
                if n.get() > 1 {
                    return 0x1200000b;
                }
            }
            p[o / 4]
        })
        .is_err()
    );
}
#[test]
fn voisins_bornes_et_versions() {
    // Taille totale en mots. Le successeur juste après est licite,
    // le même en-tête dans le dernier mot doit être rejeté.
    for (id, version, cap, n) in [
        (1, 2, 0, 11),
        (4, 1, 0, 4),
        (5, 1, 0x100, 8),
        (6, 1, 0, 3),
        (7, 1, 0, 2),
        (7, 2, 0, 3),
        (0x16, 1, 4, 6),
        (0x17, 1, 0x40200, 6),
        (0x19, 1, 0, 5),
        (0x1d, 1, 0x420, 12),
        (0x1e, 1, 0, 4),
        (0x1f, 1, 0, 3),
        (0x22, 1, 0, 3),
        (0x25, 1, 0, 3),
        (0x26, 1, 0, 9),
        (0x27, 1, 0, 6),
        (0x2a, 1, 0, 9),
    ] {
        let mut p = page((version << 16) | id);
        if id == 0x1d {
            p[2] = 0x06040001;
            p[3] = 1 << 16;
            p[16] = 0x420010;
        }
        p[65] = cap;
        p[64] |= (0x100 + 4 * n) << 20;
        lire(&p).unwrap_or_else(|e| panic!("{id:x} {e}"));
        p[64] -= 4 << 20;
        assert!(lire(&p).is_err(), "{id:x}");
        p[64] = 0xf0000 | id;
        assert!(lire(&p).is_err());
    }
    let mut p = page(0x10001);
    p[70] = 1 << 11;
    p[64] |= 0x14400000;
    assert!(lire(&p).is_err());
    p[64] += 4 << 20;
    lire(&p).unwrap();
    for (id, cap) in [(5, 0), (5, 0xff00), (0x17, 0x600), (0x1d, 0x120)] {
        let mut p = page(0x10000 | id);
        p[65] = cap;
        assert!(lire(&p).is_err());
    }
    for id in [0x19, 0x26, 0x27, 0x2a] {
        let mut p = page(0x10000 | id);
        p[19] = 3 << 4;
        assert!(lire(&p).is_err());
    }
}
#[test]
fn declaration_sans_suivi() {
    let mut p = page(0x10005);
    p[65] = 0x100;
    for (d, b, ok) in [
        (0, 0, true),
        (1, 0, false),
        (1, 1, false),
        (4, 4096, true),
        (6, 4096, false),
        (3, 0, true),
    ] {
        p[68] = d;
        p[70] = b;
        let v = observer(|o| {
            assert!(o <= 0x11c && o != 0x114);
            p[o / 4]
        });
        assert_eq!(v.is_ok(), ok);
    }
}

#[test]
fn registre_des_versions() {
    let mut lignes = include_str!("capacites.tsv").lines().skip(1);
    let mut formats = 0;
    let mut refus = 0;
    let mut p = page(0);
    for id in 0..=u16::MAX {
        let mut masque = 0u16;
        if id <= 0x3a {
            let colonnes: Vec<_> = lignes.next().unwrap().split('\t').collect();
            assert_eq!(colonnes.len(), 8);
            assert_eq!(u16::from_str_radix(colonnes[0], 16).unwrap(), id);
            assert!(colonnes.iter().all(|x| !x.is_empty()));
            if colonnes[4] != "-" {
                for v in colonnes[4].split(',') {
                    masque |= 1u16 << v.parse::<u8>().unwrap();
                }
            }
        }
        assert_eq!(
            super::rapport::natives::extensions::versions(id),
            masque,
            "{id:04x}"
        );
        formats += masque.count_ones();
        // Le décodeur réel doit s’arrêter à l’en-tête pour chaque couple
        // hors profil, y compris les trous du registre et les versions futures.
        for version in 0..16 {
            if masque & (1 << version) != 0 {
                continue;
            }
            p[64] = u32::from(id) | (version << 16);
            assert!(
                observer(|o| {
                    assert!(o <= 256, "lecture du corps interdit {id:04x} v{version}");
                    p[o / 4]
                })
                .is_err(),
                "{id:04x} v{version}"
            );
            refus += 1;
        }
    }
    assert!(lignes.next().is_none());
    assert_eq!(formats + refus, 1 << 20);
    println!(
        "Catalogue PCIe 59 positions | 65536 masques de 16 bits | {formats} couples diriges vers analyse | {refus} refus sans lecture de corps"
    );
}
