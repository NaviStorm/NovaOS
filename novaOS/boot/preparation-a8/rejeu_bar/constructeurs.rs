// SPDX-License-Identifier: MIT
//! Tests exclusivement sur pages synthétiques. Aucune cible MMIO suivie.
use super::{
    fonction,
    rapport::natives::{constructeur::Releve, *},
};
use std::cell::{Cell, RefCell};

const WIFI: u8 = 20 * 8 + 3;
const BASE: u64 = 0x2123_8000;
type Page = [u32; 1024];
fn page() -> Page {
    let mut p = [0; 1024];
    for (o, x) in [
        (0, 0xa0f08086),
        (4, 1 << 20),
        (8, 0x02800020),
        (12, 0x800000),
        (16, BASE as u32 | 4),
        (52, 64),
        (64, 0x20010),
        (256, 0x14010001),
        (0x140, 0x16410003),
        (0x164, 0x1000b),
        (0x168, 0x01400010),
        (0x16c, 0),
        (0x170, 0x31800001),
        (0x174, 0x800),
    ] {
        p[o / 4] = x;
    }
    p
}
fn titre() -> [u8; 32] {
    let mut t = [0; 32];
    t[..8].copy_from_slice(&BASE.to_le_bytes());
    t[8..16].copy_from_slice(&BASE.to_le_bytes());
    t[16..24].copy_from_slice(&16384u64.to_le_bytes());
    t[27..31].copy_from_slice(&[WIFI, 1, 1, 16]);
    t
}
fn lire(
    l: impl Fn(usize) -> u32,
    t: [u8; 32],
    d: u8,
) -> (Result<Option<Vue>, &'static str>, Option<Releve>) {
    let mut ex = [0; 16];
    ex[..8].copy_from_slice(&t[..8]);
    ex[8..].copy_from_slice(&t[16..24]);
    let f = fonction(t[27], 0xa0f08086, 0x02800020);
    let r = Registre::lire(&t, &ex, &[], &[f]).unwrap();
    let v = Cell::new(None);
    let res = observer_profils(
        l,
        |_, _| {},
        None,
        &Cell::new(None),
        Some(((0, 0, d), r)),
        &Cell::new(None),
        &v,
    );
    (res, v.get())
}
fn tracer(
    p: &Page,
) -> (
    Result<Option<Vue>, &'static str>,
    Option<Releve>,
    Vec<usize>,
) {
    let vus = RefCell::new(vec![]);
    let (r, v) = lire(
        |o| {
            assert!(o < 4096 && o % 4 == 0);
            assert!(!matches!(o, 0x144 | 0x148), "lecture du numero de serie");
            vus.borrow_mut().push(o);
            p[o / 4]
        },
        titre(),
        WIFI,
    );
    (r, v, vus.into_inner())
}
#[test]
fn dev_idle_identite_et_exclusion() {
    for rev in [0, 16, 32] {
        let mut p = page();
        p[2] = 0x02800000 | rev;
        // Retour vers un emplacement libre. SWLTR non valide,
        // position ignorée. Le décodeur CPU reste entièrement exclu.
        p[0x164 / 4] |= 0x13000000;
        p[0x130 / 4] = 0x10018;
        p[0x16c / 4] = 0xfff0000e;
        p[0x170 / 4] = 0xffc00001;
        p[0x174 / 4] = 0xfff;
        let (r, v, lu) = tracer(&p);
        r.unwrap().unwrap();
        let v = v.unwrap();
        assert_eq!(
            (v.constructeur(), v.id(), v.bar),
            (Some(0x8086), Some(16), Some((BASE, BASE, 16384)))
        );
        for o in (0x164..=0x174).step_by(4) {
            assert_eq!(lu.iter().filter(|&&x| x == o).count(), 2);
        }
    }
    let p = page();
    assert!(observer(|o| p[o / 4]).is_err());
    assert!(lire(|o| p[o / 4], titre(), WIFI - 1).0.is_err());
    let mut t = titre();
    t[29] = 0;
    assert!(lire(|o| p[o / 4], t, WIFI).0.is_err());
    t = titre();
    t[16..24].copy_from_slice(&8192u64.to_le_bytes());
    assert!(lire(|o| p[o / 4], t, WIFI).0.is_err());
    t = titre();
    t[3] ^= 1;
    assert!(lire(|o| p[o / 4], t, WIFI).0.is_err());
    // Le BAR64 peut se trouver au-dessus de 4 Gio, sans adresse de
    // référence compilée dans le lecteur.
    t = titre();
    t[4] = 7;
    t[12] = 7;
    let mut p = p;
    p[5] = 7;
    lire(|o| p[o / 4], t, WIFI).0.unwrap().unwrap();
}
#[test]
fn refus_profils_et_geometries() {
    for (o, x) in [
        (0, 0xa0f01234),
        (0, 0x31658086),
        (8, 0x02000020),
        (8, 0x02800021),
        (16, BASE as u32),
        (16, BASE as u32 | 12),
        (16, 0),
        (16, BASE as u32 + 0x4004),
        (0x164, 0x2000b),
        (0x164, 0x1681000b),
        (0x164, 0x1741000b),
        (0x168, 0x01410010),
        (0x168, 0x01400011),
        (0x168, 0x00400010),
        (0x168, 0x01300010),
        (0x168, 0xffc00010),
        (0x168, u32::MAX),
        (0x16c, 1),
        (0x16c, 16),
        (0x170, 0),
        (0x170, 0x31800003),
        (0x170, 0x31800011),
        (0x170, 0x31900001),
        (0x174, 0x400),
        (0x174, 0x2800),
        (0x174, u32::MAX),
    ] {
        let mut p = page();
        p[o / 4] = x;
        let (r, _, lus) = tracer(&p);
        let e = r.unwrap_err();
        println!("VSEC negatif +{o:x}={x:08x} {e}");
        if o <= 8 || (0x164..=0x168).contains(&o) {
            assert!(!lus.iter().any(|x| (0x16c..=0x174).contains(x)));
        }
    }
    let mut p = page();
    p[0x164 / 4] = 0x1301000b;
    p[0x130 / 4] = 0x16c10018;
    assert!(tracer(&p).0.is_err());
    // Lien descendant vers un corps déjà réservé.
    p = page();
    p[0x140 / 4] = 0x14410003;
    p[0x144 / 4] = 0x1000b;
    assert!(tracer(&p).0.is_err());
    p = page();
    p[0x140 / 4] = 0x16810003;
    p[0x168 / 4] = 0x1000b;
    p[0x16c / 4] = 0x01400010;
    assert!(tracer(&p).0.is_err());
}
#[test]
fn dvsec_autorite_distincte_et_corps_opaque() {
    for (def, id) in [(0x01001e98, 8), (0x01008086, 16), (0x01001234, 0x42)] {
        let mut p = page();
        p[0x164 / 4] = 0x10023;
        p[0x168 / 4] = def;
        p[0x16c / 4] = id;
        let (r, v, lu) = tracer(&p);
        assert!(r.unwrap_err().contains("DVSEC"));
        let v = v.unwrap();
        assert_eq!(
            (v.constructeur(), v.id()),
            (Some(def as u16), Some(id as u16))
        );
        assert!(!lu.contains(&0x170));
    }
    for h in [0x1000b, 0x10023] {
        for pos in [4088, 4092] {
            let mut p = page();
            p[0x140 / 4] = ((pos as u32) << 20) | 0x10003;
            p[pos / 4] = h;
            if pos == 4088 {
                p[1023] = 0x01408086;
            }
            assert!(tracer(&p).0.is_err());
        }
    }
    let mut p = page();
    p[0x164 / 4] = 0x10023;
    p[0x168 / 4] = 0x00808086;
    let (e, _, lu) = tracer(&p);
    assert!(e.is_err() && !lu.contains(&0x16c));
}
#[test]
fn changement_de_chaque_mot_constructeur() {
    for (o, autre) in [
        (0x164, 0x1301000b),
        (0x168, 0x01410010),
        (0x16c, 0x40000000),
        (0x170, 0x32000001),
        (0x174, 0x801),
    ] {
        let p = page();
        let mut q = p;
        q[o / 4] = autre;
        let tour = Cell::new(0);
        let (r, _) = lire(
            |off| {
                if off == 0 {
                    tour.set(tour.get() + 1);
                }
                if tour.get() == 1 {
                    p[off / 4]
                } else {
                    q[off / 4]
                }
            },
            titre(),
            WIFI,
        );
        assert!(r.is_err(), "+{o:x}");
    }
}

#[test]
fn lien_modifie_ne_conduit_pas_a_une_nouvelle_lecture() {
    let p = page();
    let passage = Cell::new(0);
    let (r, _) = lire(
        |o| {
            if o == 0 {
                passage.set(passage.get() + 1);
            }
            if passage.get() == 2 {
                assert!(o != 0x144, "nouveau lien suivi avant le refus");
                if o == 0x100 {
                    return 0x14410001;
                }
            }
            p[o / 4]
        },
        titre(),
        WIFI,
    );
    assert_eq!(r.unwrap_err(), "configuration ECAM instable");
}
