// SPDX-License-Identifier: MIT
//! Deux mots observés par machine. Les routes et les autres registres sont simulés.
use super::rapport::natives::{extensions::Dpc, observer_dpc};
use std::cell::Cell;
type Page = [u32; 1024];

fn page(intel: bool) -> Page {
    let mut p = [0; 1024];
    p[1] = 1 << 20;
    p[13] = 64;
    if intel {
        p[0] = 0x9a238086;
        p[2] = 0x06040001;
        p[3] = 0x810000;
        p[16] = 0x00420010; // Port racine v2 non FLIT simulé
        p[64] = 0xa0010003;
        p[640] = 0x0001001d;
        p[641] = 0x00000020;
    } else {
        p[0] = 0x139b10de;
        p[2] = 0x030200a2;
        p[16] = 0x00020010;
        p[64] = 0x60010003;
        p[384] = 0x9001000b;
        p[385] = 0x02410001;
    }
    p
}

fn lire(l: impl Fn(usize) -> u32) -> (Result<(), &'static str>, Option<Dpc>) {
    let d = Cell::new(None);
    let r = observer_dpc(
        |o| {
            assert!(o < 4096 && o % 4 == 0);
            l(o)
        },
        |_, _| {},
        None,
        &Cell::new(None),
        None,
        &Cell::new(None),
        &Cell::new(None),
        &d,
    )
    .map(|v| assert!(v.is_some()));
    (r, d.get())
}
fn voir(p: &Page) -> (Result<(), &'static str>, Option<Dpc>) {
    lire(|o| {
        assert!(!(0xa08..0xa44).contains(&o), "journal ou statut +{o:x}");
        assert!(!(0x608..0x624).contains(&o), "corps NVIDIA +{o:x}");
        p[o / 4]
    })
}
#[test]
fn releves_et_portee() {
    let lignes: Vec<_> = include_str!("fab25cc7.txt")
        .lines()
        .filter(|l| !l.starts_with('#'))
        .collect();
    assert_eq!(
        lignes,
        [
            "5681/5682 0000:01:00.0 600 9001000b 02410001 247 0 0 0/2 VSEC 000b | profil constructeur inconnu",
            "5679/5680 0000:00:07.0 a00 0001001d 00000020 55 0 0 0/4 DPC | journal RP non borne"
        ]
    );
    assert!(
        include_str!("dynabook.pci")
            .contains("qr 0000:00:07.0 9a238086 00100007 06040001 00810010")
    );
    assert!(include_str!("msi.pci").contains("qr 0000:01:00.0 139b10de 00100006 030200a2"));
    let p = page(true);
    let (ok, r) = voir(&p);
    ok.unwrap();
    let r = r.unwrap();
    assert_eq!(
        (r.entete, r.brut, r.annonce(), r.fin, r.opaque),
        (0x1001d, 32, 0, Some(4096), true)
    );
    for (i, w) in [
        (0, 0x9a248086),
        (0, 0x9a231234),
        (2, 0x06040002),
        (2, 0x06040101),
        (3, 0),
        (16, 0x20010),
        (16, 0x410010),
        (16, 0x620010),
        (16, 0x80420010),
        (640, 0x2001d),
        (640, 0x1801001d),
        (641, 0x10020),
        (641, u32::MAX),
    ] {
        let mut q = p;
        q[i] = w;
        assert!(voir(&q).0.is_err(), "{i} {w:x}");
    }
    let mut q = p;
    q[64] = 0x20010003;
    q[128] = p[640];
    q[129] = p[641];
    assert!(voir(&q).0.is_err());
    // Une zone de 4 mots seulement ne suffit jamais au cas opaque.
    q[64] = 0xfd010003;
    q[1012] = p[640];
    q[1013] = p[641];
    assert!(voir(&q).0.is_err());
    println!(
        "DPC 9a23 +a00=0001001d +a04=00000020 taille brute=0 fin=1000 simulation port v2 sans FLIT | statut et journal non lus"
    );
}

// Relevé MOA fa8940c9, 0000:00:07.1. Le lien entrant, le reste
// de la fonction et les autres variantes de la boucle sont simulés.
#[test]
fn famille_intel_et_second_port() {
    let mut p = page(true);
    p[0] = 0x9a25_8086;
    p[16] = 0x0142_0010;
    assert_eq!((p[2], p[640], p[641]), (0x06040001, 0x0001001d, 0x20));
    assert!(include_str!("dynabook.pci").contains("qr 0000:00:07.1 9a258086 00100007 06040001"));
    let (v, r) = voir(&p);
    v.unwrap();
    let r = r.unwrap();
    assert_eq!((r.flags, r.annonce(), r.opaque, r.fin), (0x142, 0, true, Some(4096)));
    assert!(!r.flit());
    let attendus = [
        0x461f, 0x462f, 0x463f, 0x466e, 0x8a1d, 0x8a1f, 0x8a21, 0x8a23,
        0x9a23, 0x9a25, 0x9a27, 0x9a29, 0x9a2b, 0x9a2d, 0x9a2f, 0x9a31,
        0xa72f, 0xa73f, 0xa76e,
    ];
    // Vérifier également les trous et les limites des familles Intel.
    for id in 0..=0xffffu32 {
        let ident = id << 16 | 0x8086;
        assert_eq!(super::rapport::natives::extensions::interdit(ident, 0xa08),
                   attendus.contains(&id));
    }
    for id in attendus {
        p[0] = id << 16 | 0x8086;
        let (v, r) = voir(&p);
        v.unwrap();
        let r = r.unwrap();
        assert!(r.opaque && r.annonce() == 0 && r.fin == Some(4096));
        for (i, w) in [(0, id << 16 | 0x1234), (2, 0x06040002), (3, 0),
                       (16, 0x81420010), (640, 0x1001001d), (641, 0x21),
                       (641, 0x120), (641, 0x2020), (64, 0xa0810003)] {
            let mut q = p;
            q[i] = w;
            assert!(lire(|o| { assert!(o < 0xa08); q[o / 4] }).0.is_err(), "{id:x} {i} {w:x}");
        }
        let n = Cell::new(0);
        assert!(lire(|o| {
            assert!(o < 0xa08);
            if o == 0xa04 {
                n.set(n.get()+1);
                if n.get() > 1 { return 0x420; }
            }
            p[o/4]
        }).0.is_err());
    }
    println!("DPC 9a25 flags=0142 +a00=0001001d +a04=00000020 | 19 variantes et contre-epreuves | aucune lecture du journal");
}

#[test]
fn tailles_et_support_flit() {
    for flit in [false, true] {
        for rp in [false, true] {
            for n in 0..32u32 {
                let mut p = page(true);
                p[0] = 0x12348086;
                if flit {
                    p[16] |= 1 << 31;
                }
                p[641] = u32::from(rp) * 32 | ((n & 15) << 8) | ((n & 16) << 9);
                let (v, r) = voir(&p);
                let r = r.unwrap();
                assert_eq!(r.annonce() as u32, if flit { n } else { n & 15 });
                let ok = if rp {
                    !flit && (4..=9).contains(&n)
                } else {
                    n == 0
                };
                assert_eq!(v.is_ok(), ok, "{flit} {rp} {n} {v:?}");
                if ok {
                    assert_eq!(r.fin, Some(if rp { 0xa20 + 4 * n as u16 } else { 0xa0c }));
                    assert!(!r.opaque);
                }
                if !flit && n >= 16 {
                    assert_eq!(v.unwrap_err(), "DPC | bit 13 reserve sans support FLIT");
                }
            }
        }
    }
    println!(
        "DPC 128 combinaisons RP x support FLIT x taille | lecture limitee a en-tete et cap/ctrl"
    );
}

#[test]
fn chaine_complete_et_interdictions() {
    let mut p = page(true);
    // Ordre descendant valide avant le suffixe. Aucune dépendance à la
    // position de DPC dans l'ordre des adresses de la chaîne.
    p[64] = 0x30010003;
    p[192] = 0x18010003;
    p[96] = 0xa0010003;
    voir(&p).0.unwrap();
    // Un DSN précédent occupe la tête DPC. Une autre chaîne pointe dans
    // le journal avant même de référencer DPC. Aucun accès matériel.
    let mut q = p;
    q[96] = 0x9fc10003;
    q[639] = 0xa0010003;
    assert!(voir(&q).0.is_err());
    for o in (0xa08..4096).step_by(4) {
        q = p;
        q[96] = (o as u32) << 20 | 0x10003;
        assert!(
            lire(|x| {
                assert!(x < 0xa08);
                q[x / 4]
            })
            .0
            .is_err()
        );
    }
    // Le corps réservé d'une table VC antérieure tombe dans le suffixe
    // sans qu'aucun de ses mots ne soit lu.
    q = p;
    q[96] = 0xa0010002;
    q[97] = 0x11 | 3 << 10;
    q[98] = 0x1000000b;
    q[99] = 2;
    q[100] = 0x90000021;
    q[101] = 0x80000001;
    assert!(
        lire(|o| {
            assert!(o < 0xa08);
            q[o / 4]
        })
        .0
        .unwrap_err()
        .contains("chevauchement")
    );
    // Taille normale 4 DW. Dernier mot protégé, voisin exact admissible.
    q = page(true);
    q[0] = 0x12348086;
    q[641] = 0x420;
    for o in (0xa04..0xa30).step_by(4) {
        q[640] = (o as u32) << 20 | 0x1001d;
        assert!(voir(&q).0.is_err());
    }
    q[640] = 0xa301001d;
    q[652] = 0x10003;
    lire(|o| {
        assert!(!(0xa08..0xa30).contains(&o));
        q[o / 4]
    })
    .0
    .unwrap();
    q[652] = 0x1001d;
    assert_eq!(lire(|o| q[o / 4]).0.unwrap_err(), "DPC | doublon");
    for off in (0xfd4..=0xffc).step_by(4) {
        q[64] = (off as u32) << 20 | 0x10003;
        q[off / 4] = 0x1001d;
        if off < 0xffc {
            q[off / 4 + 1] = 0x420;
        }
        assert!(voir(&q).0.is_err());
    }
}

#[test]
fn nvidia_et_instabilite() {
    let mut p = page(false);
    let refus = "VSEC NVIDIA | effets et ressources GM107 non prouves";
    for mot in [0, 0x1234_0000, u32::MAX] {
        p[386..393].fill(mot);
        let (v, _) = lire(|o| {
            assert!(o <= 0x604);
            p[o / 4]
        });
        assert_eq!(v.unwrap_err(), refus);
    }
    for o in (0x608..0x624).step_by(4) {
        let mut q = p;
        q[64] = (o as u32) << 20 | 0x10003;
        assert!(voir(&q).0.is_err());
        q = p;
        q[384] = (o as u32) << 20 | 0x1000b;
        assert!(voir(&q).0.unwrap_err().contains("chevauchement"));
    }
    for (i, w) in [
        (385, 0x00710001),
        (385, 0x02310001),
        (385, 0xfff10001),
        (384, 0x9002000b),
        (385, 0x02420001),
        (385, 0x02410002),
        (0, 0x139c10de),
    ] {
        let mut q = p;
        q[i] = w;
        assert!(voir(&q).0.is_err());
    }
    for (intel, off) in [
        (false, 0x600),
        (false, 0x604),
        (true, 0xa00),
        (true, 0xa04),
        (true, 64),
    ] {
        let p = page(intel);
        let n = Cell::new(0);
        let (r, _) = lire(|o| {
            assert!(if intel { o <= 0xa04 } else { o <= 0x604 });
            let w = p[o / 4];
            if o != off {
                return w;
            }
            n.set(n.get() + 1);
            if n.get() == 1 { w } else { w ^ 1 }
        });
        assert!(r.unwrap_err().contains("instable"), "{off:x} {r:?}");
    }
    println!("VSEC 139b rev a2 +600=9001000b +604=02410001 | refus | corps=0 suite=0 miroir=0");
}
