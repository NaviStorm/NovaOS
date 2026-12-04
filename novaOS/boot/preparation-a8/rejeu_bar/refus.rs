// SPDX-License-Identifier: MIT
use super::*;
use core::cell::Cell;

#[test]
fn erreurs_distinguees_et_mots_bruts() {
    let d = Cell::new(None);
    for (o, x, motif) in [
        (16, 6, "type memoire BAR reserve 11"),
        (36, 4, "BAR64 sans mot haut dans entete"),
        (20, 0x100002, "BAR sous 1 Mio hors plage"),
        (24, 8, "BAR sans base | MSE actif"),
        (28, u32::MAX, "BAR illisible"),
        (32, 3, "bit reserve BAR IO"),
    ] {
        let r = observer_detail(
            |p| {
                if p == o {
                    x
                } else {
                    match p {
                        0 => 0xaaaa8086,
                        4 => 2,
                        12 => 0x800000,
                        _ => 0,
                    }
                }
            },
            |_, _| {},
            None,
            &d,
        );
        assert_eq!(r.unwrap_err(), motif);
        let b = d.get().unwrap();
        assert_eq!(
            (b.ident, b.entete, b.commande, b.offset, b.bas, b.haut),
            (0xaaaa8086, 128, 2, o, x, None)
        );
    }
    let c = Cell::new(0);
    let r = observer_detail(
        |p| match p {
            0 => 0xaaaa8086,
            16 => 4,
            20 => c.replace(c.get() + 1) + 1,
            _ => 0,
        },
        |_, _| {},
        None,
        &d,
    );
    assert_eq!(r.unwrap_err(), "configuration ECAM instable");
    assert_eq!(d.get().unwrap().haut, Some(2));
}
#[test]
fn identite_et_format_avant_tout_bar() {
    let d = Cell::new(None);
    let inconnu = |p| {
        assert_eq!(p, 0);
        0xaaaa8086
    };
    assert!(observer_detail(inconnu, |_, _| {}, Some(None), &d).is_err());
    let f = fonction(0, 0, 0xbbbb8086, 0);
    assert!(observer_detail(inconnu, |_, _| {}, Some(Some(&f)), &d).is_err());
    assert!(
        observer_detail(
            |p| match p {
                0 => f.ident,
                4 | 8 => 0,
                12 => 2 << 16,
                _ => panic!(),
            },
            |_, _| {},
            Some(Some(&f)),
            &d
        )
        .is_err()
    );
    assert_eq!(d.get().unwrap().entete, 2);
    let c = Cell::new(0);
    assert!(
        observer(|p| match p {
            0 => f.ident,
            12 => c.replace(0x800000),
            _ => 0,
        })
        .is_err()
    );
}
#[test]
fn non_implante_ports_et_contradiction_efi() {
    let f = fonction(0, 0, 0xaaaa8086, 0);
    let racine = plage(0xa0000000, 4096, [0; 8]);
    let barre = plage(0xa0000000, 4096, [0, 0, 0, 0, 1, 1, 16, 0]);
    let page = |lo| {
        observer(|o| match o {
            0 => f.ident,
            16 => lo,
            _ => 0,
        })
    };
    for lo in [0, 0x3001] {
        for (t, ok) in [(&racine, true), (&barre, false)] {
            let e = exclusions(t);
            let reg = Registre::lire(t, &e, &[], &[f]).unwrap();
            let r = explorer(&[(0, 0, 0)], reg, &[f], |a| {
                if a.2 == 0 { page(lo) } else { Ok(None) }
            });
            assert_eq!(r.is_ok(), ok);
        }
    }
    let e = exclusions(&racine);
    let reg = Registre::lire(&racine, &e, &[], &[f]).unwrap();
    let r = explorer(&[(0, 0, 0)], reg, &[f, Fonction { devfn: 1, ..f }], |a| {
        assert_eq!(a.2, 0);
        page(0)
    });
    assert_eq!(
        r.unwrap_err(),
        "EFI annonce un voisin sur slot monofonction"
    );
    let e = exclusions(&barre);
    let reg = Registre::lire(&barre, &e, &[], &[f]).unwrap();
    assert!(
        explorer(&[(0, 0, 0)], reg, &[f], |a| if a.2 == 0 {
            page(0xa0000002)
        } else {
            Ok(None)
        })
        .is_err()
    );
}
#[test]
fn pont_ne_decode_pas_les_bus_comme_bar_et_refuse_ari() {
    let pont = |ari| {
        observer(|p| match p {
            0 => 0xaaaa8086,
            4 => 1 << 20,
            8 => 0x06040001,
            12 => 1 << 16,
            24 => 0x060606,
            28 | 48 => panic!("pas un BAR"),
            32 | 36 => 0xfff0,
            52 => 64,
            64 => 0x420010,
            104 => ari,
            _ => 0,
        })
    };
    assert!(pont(0).is_ok());
    assert_eq!(pont(32).unwrap_err(), "routage ARI non qualifie");
}
#[test]
fn rebar_identifie_le_mot_bas_et_les_tailles_incompatibles() {
    let f = fonction(0, 0, 0xaaaa8086, 0);
    let t = plage(1 << 32, 2 << 20, [0, 0, 0, 0, 1, 1, 16, 0]);
    let e = exclusions(&t);
    let r = Registre::lire(&t, &e, &[], &[f]).unwrap();
    let p = rapport::apertures::geometrie::Plan::nouveau(
        &[(0, 0xc0000001)],
        [(0xc0000000, 0, 0, 0)].into_iter(),
    )
    .unwrap();
    let d = Cell::new(None);
    for (ctrl, ok) in [(32, false), (33, false), (288, true)] {
        let a = explorer_plan_detail(
            &[(0, 0, 0)],
            &p,
            r,
            &[f],
            |a, _| {
                if a.2 != 0 {
                    return Ok(None);
                }
                observer_detail(
                    |o| match o {
                        0 => f.ident,
                        4 => 1 << 20,
                        16 => 4,
                        20 => 1,
                        52 => 64,
                        64 => 16,
                        256 => 0x10015,
                        260 => 48,
                        264 => ctrl,
                        _ => 0,
                    },
                    |_, _| {},
                    Some(Some(&f)),
                    &d,
                )
            },
            &d,
        );
        assert_eq!(a.is_ok(), ok);
        if !ok {
            assert_eq!(d.get().unwrap().rebar, Some((264, 48, ctrl)));
        }
        if ctrl == 32 {
            let b = d.get().unwrap();
            assert_eq!((b.haut, b.efi), (Some(1), Some((1 << 32, 2 << 20))));
        }
    }
}
