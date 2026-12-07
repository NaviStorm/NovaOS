// SPDX-License-Identifier: MIT
// Séquences et topologies synthétiques, sauf mots du A113 explicitement indiqués.
#[path = "perimetre.rs"]
mod groupes;

#[test]
fn perimetre_sans_acs_et_alias_transitifs() {
    use groupes::*;
    let f = Fonction {
        rid: 0x08,
        unite: 4096,
        pont: Some((1, 1)),
        commande: Some(7),
        acs: None,
        opaque: false,
        stockage: false,
        rmrr: false,
    };
    let mut fs = [
        f,
        Fonction {
            rid: 0xe3,
            pont: Some((3, 3)),
            acs: Some((31, 0)),
            ..f
        },
        Fonction {
            rid: 0xfa,
            pont: None,
            stockage: true,
            rmrr: true,
            ..f
        },
        Fonction {
            rid: 0x100,
            pont: None,
            opaque: true,
            unite: 8192,
            ..f
        },
        Fonction {
            rid: 0x300,
            pont: None,
            commande: None,
            ..f
        },
    ];
    let preuve = || Frontiere {
        pont: 0xe3,
        alias_exhaustifs: true,
        racine_sans_bypass: true,
        translations_bornees: true,
        routes_figees: true,
    };
    let r = analyser(&fs, 0x300, &[], &[preuve()]).unwrap();
    assert_eq!(
        (
            r.membres.len(),
            r.meme_unite,
            r.stockage_unite,
            r.actifs_ou_inconnus,
            r.opaques,
            r.reserves,
            r.amont
        ),
        (5, 4, 1, 5, 1, 1, Some(0xe3))
    );
    // CAP 000f observé. Le contrôle 000f est contrefactuel. Même
    // l'activation de tous ces bits laisserait Upstream Forwarding absent.
    for ctl in [0,15,29] {
        fs[1].acs=Some((15,ctl));
        let g=analyser(&fs,0x300,&[],&[preuve()]).unwrap();
        assert_eq!((g.membres.len(),g.opaques,g.reserves),(5,1,1));
        let s=obstacles(&fs,0x300).unwrap();
        assert!(s.contains("capacite insuffisante") && s.contains("Racine 4 SID")
            && s.contains("G 00000100 DRHD 2000 opaque") && s.contains("RMRR stockage"));
    }
    fs[1].acs = Some((31, 29));
    assert_eq!(analyser(&fs, 0x300, &[], &[]).unwrap().membres.len(), 5);
    for i in 0..4 {
        let mut p = preuve();
        match i {
            0 => p.alias_exhaustifs = false,
            1 => p.racine_sans_bypass = false,
            2 => p.translations_bornees = false,
            _ => p.routes_figees = false,
        }
        assert_eq!(analyser(&fs, 0x300, &[], &[p]).unwrap().membres.len(), 5);
    }
    let r = analyser(&fs, 0x300, &[], &[preuve()]).unwrap();
    assert_eq!((r.membres, r.stockage_unite), (vec![0x300], 1));
    assert_eq!(
        analyser(&fs, 0x300, &[(0x300, 0xfa), (0xfa, 0x100)], &[preuve()])
            .unwrap()
            .opaques,
        1
    );
    assert!(analyser(&fs, 0x300, &[(0x300, 0xffff)], &[preuve()]).is_err());
    fs[1].pont = Some((1, 3));
    assert!(analyser(&fs, 0x300, &[], &[]).is_err());
}

#[test]
fn acs_decale_racine_et_collisions() {
    use super::rapport::natives::*;
    use core::cell::Cell;
    // 8086:A113 F1, +140 et +144 observés. +148 et reste simulés.
    let essai = |id: u32, h: u32, cap: u32, ctl: u32, instable: bool, retour: u32| {
        let n = Cell::new(0);
        let r = observer(|o| match o {
            0 => id,
            4 => 0x00100007,
            8 => 0x060400f1,
            12 => 1 << 16,
            24 => 0x30300,
            52 => 64,
            64 => 0x00420010,
            256 => 0x14010001,
            0x140 => h,
            0x144 => cap,
            0x148 => {
                n.set(n.get() + 1);
                ctl ^ u32::from(instable && n.get() > 1)
            }
            0x220 => retour,
            _ => 0,
        });
        (r, n.get())
    };
    let h = 0x2201000d;
    for d in [
        0xa110, 0xa113, 0xa11f, 0xa167, 0xa16a, 0xa290, 0xa29f, 0xa2e7, 0xa2ee, 0x9d10, 0x9d1b,
    ] {
        let (v, n) = essai(d << 16 | 0x8086, h, 15, 5, false, 0);
        assert_eq!(v.unwrap().unwrap().isolation.unwrap().acs, Some((15, 5)));
        assert!(n >= 4);
    }
    let id = 0xa1138086;
    assert_eq!(essai(0xa1131234, h, 15, 5, false, 0).1, 0);
    assert!(essai(id, h, 15, 16, false, 0).0.is_err());
    assert!(essai(id, h, 15, 1, true, 0).0.is_err());
    for (mot, suite) in [(0x1481000d, 0), (h, 0x14810003)] {
        let (r, n) = essai(id, mot, 15, 1, false, suite);
        assert!(r.is_err());
        assert_eq!(n, 0);
    }
}
