// SPDX-License-Identifier: MIT
// Les ponts, fenêtres et DRHD ci-dessous sont des fixtures. Seuls les mots
// du pont hôte et du SPI signalés dans le rapport sont des relevés physiques.
use super::rapport::{self, Fonction, decodeurs::*, natives::*};

fn fonction(bus: u8, devfn: u8, ident: u32, classe: u32) -> Fonction {
    Fonction {
        segment: 0,
        bus,
        devfn,
        ident,
        classe,
        pont: None,
        config_eth: None,
        pcie: None,
    }
}
fn plage(b: u64, n: u64, fin: [u8; 8]) -> Vec<u8> {
    [b.to_le_bytes(), b.to_le_bytes(), n.to_le_bytes(), fin].concat()
}
fn exclusions(e: &[u8]) -> Vec<u8> {
    e.chunks_exact(32)
        .flat_map(|p| p[..8].iter().chain(&p[16..24]).copied())
        .collect()
}
#[test]
fn carte_finale_prioritaire_meme_avec_decodeur() {
    let p = Attribution::page(0x2000, Nature::Vtd).unwrap();
    assert!(p.opposer(Nature::Inconnue, 0, 8192).is_ok());
    for n in [
        Nature::Ram,
        Nature::Firmware,
        Nature::Protege,
        Nature::Acpi,
        Nature::Pci,
        Nature::Pont,
        Nature::Fixe,
        Nature::Inconnue,
    ] {
        assert!(p.opposer(n, 0x2fff, 1).is_err());
        assert!(p.opposer(n, u64::MAX, 1).is_err());
        assert!(p.opposer(n, 0, 0).is_err());
    }
    for t in 0u32..=16 {
        let mut carte = [0; 40];
        carte[..4].copy_from_slice(&t.to_le_bytes());
        carte[8..16].copy_from_slice(&8192u64.to_le_bytes());
        carte[24] = 1;
        assert_eq!(p.carte_efi(&carte, 40).is_ok(), matches!(t, 0 | 11));
    }
}
#[test]
fn msi_sans_dxe_remise_complete_et_non_interchangeable() {
    let mut r = vec![0u8; 232];
    r[..8].copy_from_slice(b"NVPCIR02");
    r[8..12].copy_from_slice(&[2, 1, 1, 0]);
    r[76..80].copy_from_slice(&0x46590002u32.to_le_bytes());
    r[80] = 232;
    r[90] = 32;
    r[104..112].copy_from_slice(&0xe0000001u64.to_le_bytes());
    r[112..120].copy_from_slice(&0xfed10001u64.to_le_bytes());
    r[120] = 4;
    r[124] = 1;
    r[140..144].copy_from_slice(&0x19108086u32.to_le_bytes());
    r[144..148].copy_from_slice(&0x06000007u32.to_le_bytes());
    let t = plage(0x80000000, 4096, [0, 0, 0, 0, 0, 4, 0, 0]);
    r[152..168].copy_from_slice(&exclusions(&t));
    r[168..200].copy_from_slice(&t);
    r[200..208].copy_from_slice(b"NVSTAT01");
    r[212] = 1;
    r[216] = 1;
    let mut v3 = r.clone();
    v3[76] = 3;
    v3[90] = 0;
    v3[121] = 1;
    v3[132] = 1;
    let mut pi = [0u8; 56];
    pi[3] = 0xe0;
    pi[11] = 0x10;
    pi.copy_within(0..16, 16);
    pi[32] = 1;
    pi[48] = 1;
    pi[52] = 5;
    v3.splice(168..168, pi);
    let n = v3.len() as u32;
    v3[80..84].copy_from_slice(&n.to_le_bytes());
    let preuve = rapport::lire(&v3)
        .unwrap()
        .ressources
        .unwrap()
        .fait(0)
        .unwrap();
    assert!(preuve.compatible((0xe0000000, 0x10000000), true));
    for i in [132, 184, 192, 223] {
        let mut faux = v3.clone();
        faux[i] ^= 1;
        assert!(rapport::lire(&faux).is_err());
    }
    let inv = rapport::lire(&r).unwrap();
    assert!(!inv.ressources.unwrap().pi_complet);
    disponible(0x62012671, 0x62012671).unwrap();
    assert_eq!(voisin(0xfed19001), Ok(Some(0xfed19000)));
    assert_eq!(voisin(0xfed18001), Ok(Some(0xfed18000)));
    let reg = inv.origines.unwrap();
    assert!(reg.exclure(0xfed10000, 0x8000).is_ok());
    for i in [88, 121, 152, 184, 199, 212] {
        let mut x = r.clone();
        x[i] ^= 1;
        assert!(rapport::lire(&x).is_err());
    }
}
#[test]
fn tgl_spi_exclu_uniquement_et_lecture_double() {
    let fs = [
        fonction(0, 0, 0x9a148086, 0x06000001),
        fonction(0, 253, 0xa0a48086, 0x0c800020),
    ];
    let t = [
        plage(0xfe010000, 4096, [0, 0, 0, 253, 5, 6, 16, 0]),
        plage(0x6a000000, 0x1a420000, [0, 0, 0, 0, 0, 4, 0, 0]),
    ]
    .concat();
    let mut fixe = [0u8; 24];
    fixe[..8].copy_from_slice(&t[..8]);
    fixe[8..12].copy_from_slice(&t[..4]);
    fixe[12..14].copy_from_slice(&0x402u16.to_le_bytes());
    fixe[17] = 253;
    let registre = Registre::lire(&t, &exclusions(&t), &fixe, &fs).unwrap();
    disponible(0xf2006410, 0xf2006410).unwrap();
    assert!(registre.exclure(0xfe010000, 4096).is_err());
    assert!(registre.exclure(0xfedc0000, 0x20000).is_ok());
    let lire = |(_, _, d), bar| {
        observer(|o| match (d, o) {
            (0, 0) => fs[0].ident,
            (0, 8) => fs[0].classe,
            (253, 0) => fs[1].ident,
            (253, 4) => 0x402,
            (253, 8) => fs[1].classe,
            (253, 16) => bar,
            (0 | 253, _) => 0,
            _ => u32::MAX,
        })
    };
    assert_eq!(
        explorer(&[(0,0,255)], registre, &fs, |a| lire(a, 0xfe010000))
            .unwrap()
            .fonctions,
        2
    );
    assert!(explorer(&[(0,0,255)], registre, &fs, |a| lire(a, 0xfe020000)).is_err());
    let mut x = t.clone();
    x[40] ^= 1;
    assert!(Registre::lire(&x, &exclusions(&x), &fixe, &fs).is_err());
}
#[test]
fn pci_discontinu_pont_bar64_capacites_et_disparition() {
    let mut fs = [
        fonction(0, 24, 0x12348086, 0x06040001),
        fonction(7, 43, 0x56788086, 0x03000001),
    ];
    fs[0].pont = Some((7, 7));
    let t = [
        plage(1 << 32, 1 << 20, [0, 0, 0, 24, 4, 4, 36, 0]),
        plage(1 << 32, 4096, [0, 0, 7, 43, 1, 1, 16, 0]),
    ]
    .concat();
    let reg = Registre::lire(&t, &exclusions(&t), &[], &fs).unwrap();
    let scan = |dernier, haut| {
        explorer(&[(0,0,dernier)], reg, &fs, |(_, b, d)| {
            observer(|o| match (b, d, o) {
                (0, 24, 0) => fs[0].ident,
                (0, 24, 8) => fs[0].classe,
                (0, 24, 12) => 1 << 16,
                (0, 24, 24) => 0x070700,
                (0, 24, 32) => 0xfff0,
                (0, 24, 36) => 0x10001,
                (0, 24, 40 | 44) => 1,
                (0, 24, _) => 0,
                (7, 43, 0) => fs[1].ident,
                (7, 43, 8) => fs[1].classe,
                (7, 43, 16) => 4,
                (7, 43, 20) => haut,
                (7, 43, 4) => 1 << 20,
                (7, 43, 52) => 64,
                (7, 43, 64) => 0x5005,
                (7, 43, 80) => 0x6011,
                (7, 43, 96) => 16,
                (7, 43, 256) => 0x1000d,
                (7, 43, _) => 0,
                _ => u32::MAX,
            })
        })
    };
    let b = scan(7, 1).unwrap();
    assert_eq!((b.fonctions, b.ponts, b.msi, b.msix), (2, 1, 1, 1));
    assert!(scan(6, 1).is_err());
    assert!(scan(7, 2).is_err());
    assert!(explorer(&[(0,0,7)], reg, &fs, |_| Ok(None)).is_err());
    let appel = core::cell::Cell::new(0);
    assert!(
        observer(|o| if o == 0 {
            appel.replace(0x12348086) + 2
        } else {
            0
        })
        .is_err()
    );
}
#[test]
fn conflit_local_et_portee_drhd() {
    let a = [0x101001, 0x102001, 0, 0x101001, 0, 0, 0];
    let mut d = Decodeurs::par_unite(Famille::TigerLake, &a, &a).unwrap();
    assert!(d.source(0x101000, Portee::Graphique).is_err());
    assert!(d.source(0x102000, Portee::Defaut).is_ok());
    d.borner_voisin(0x102001, 4096, (0x200000, 0x20000))
        .unwrap();
    assert!(d.source(0x102000, Portee::Defaut).is_err());
}

#[test]
fn decouverte_sans_handles_sur_deux_segments() {
    let mut vus = Vec::new();
    let lire = |(_, _, d)| {
        observer(|o| match (d, o) {
            (252, 0) => 0x12348086,
            (252, _) => 0,
            _ => u32::MAX,
        })
    };
    let b = decouvrir(&[(0, 32, 35), (7, 32, 35)], lire, |a, _| {
        vus.push(a);
        Ok(())
    })
    .unwrap();
    assert_eq!(b.fonctions, 2);
    assert_eq!(vus, [(0, 32, 252), (7, 32, 252)]);
    assert!(decouvrir(&[(7, 32, 35), (7, 35, 40)], lire, |_, _| Ok(())).is_err());
}

#[test]
fn taille_rebar_courante_et_borne_efi_doivent_concorder() {
    let fs = [fonction(0, 0, 0x12348086, 0x03000001)];
    let t = plage(0x80000000, 1 << 20, [0, 0, 0, 0, 1, 1, 16, 0]);
    let r = Registre::lire(&t, &exclusions(&t), &[], &fs).unwrap();
    let essai = |ctrl| {
        explorer(&[(0,0,0)], r, &fs, |(_, _, d)| {
            observer(|o| match (d, o) {
                (0, 0) => fs[0].ident,
                (0, 8) => fs[0].classe,
                (0, 4) => 1 << 20,
                (0, 16) => 0x80000000,
                (0, 52) => 64,
                (0, 64) => 16,
                (0, 256) => 0x10015,
                (0, 260) => 0x30,
                (0, 264) => ctrl,
                (0, _) => 0,
                _ => u32::MAX,
            })
        })
    };
    assert!(essai(32).is_ok());
    for v in [0, 33, 0x120, 0x220, 0x3f20] {
        assert!(essai(v).is_err());
    }
}

#[test]
fn liens_pcie_non_monotones_et_collisions() {
    let scan = |a: u32, b: u32, c: u32| {
        observer(|p| match p {
            0 => 0x19108086,
            4 => 1 << 20,
            8 => 0x06000007,
            52 => 64,
            64 => 16,
            0x100 => a,
            0x280 => b,
            0x180 => c,
            _ => 0,
        })
    };
    // La photo MSI ne donne pas les offsets. L'ancien test rejetait 280 -> 180.
    let a = 0x28010001;
    let b = 0x1801000d;
    let v = scan(a, b, 0x1000f).unwrap().unwrap();
    assert_eq!(v.retour, Some((0x280, 0x180)));
    assert_eq!(v.isolation.unwrap().supports, 1);
    assert!(scan(a, b, 0x1000d).unwrap().unwrap().isolation.is_none());
    for (x, y) in [
        (0x28010001, 0),
        (0x18110001, 0),
        (0x04010001, 0),
        (b, 0x10010001),
        (b, 0x20010), // version SR-IOV non prise en charge
        (b, 0x28410001),
    ] {
        assert!(scan(a, x, y).is_err());
    }
    assert!(scan(a, 0xffc10001, 0).is_ok()); // dernier en-tête nul
    assert!(scan(a, b, 0x1a010001).is_err()); // lien dans le corps AER
    assert!(scan(a, b, 0x28410015).is_err());
    // ReBAR se termine avant 4 Kio même si son successeur est en amont.
    let rebar = |p: u32| {
        observer(|o| match o {
            0 => 0x12348086,
            4 => 1 << 20,
            16 => 0x80000000,
            52 => 64,
            64 => 16,
            0x100 => a,
            0x280 => (p << 20) | 0x10015,
            0x284 => 16,
            0x288 => 32,
            _ => 0,
        })
    };
    assert!(rebar(0x180).is_ok());
    assert!(rebar(0x284).is_err());
    let tour = core::cell::Cell::new(false);
    assert!(
        observer(|o| match o {
            0 => 0x12348086,
            4 => 1 << 20,
            52 => 64,
            64 => 16,
            0x100 =>
                if tour.replace(true) {
                    0x18010001
                } else {
                    a
                },
            _ => 0,
        })
        .is_err()
    );
}

#[test]
fn parcours_deux_racines_avec_origine_non_nulle_et_trou() {
    let mut fs = [
        fonction(0, 0, 0x12348086, 0x06000001),
        fonction(37, 0, 0x56788086, 0x06000001),
    ];
    fs[1].segment = 9;
    let racine = plage(0x80000000, 4096, [0; 8]);
    let reg = Registre::lire(&racine, &exclusions(&racine), &[], &fs).unwrap();
    let plages = [
        (0xc0000000, 0, 0, 0),
        (0xd0000000, 9, 37, 38),
        (0xd0000000, 9, 41, 41),
    ];
    let plan = rapport::apertures::geometrie::Plan::nouveau(
        &[(9, 0xd0000001), (0, 0xc0000001)],
        plages.into_iter(),
    )
    .unwrap();
    let mut pages = 0;
    let bilan = explorer_plan(
        &[(0, 0, 0), (9, 37, 41)],
        &plan,
        reg,
        &fs,
        |(s, b, d), p| {
            assert_eq!(
                p,
                if s == 0 { 0xc0000000 } else { 0xd2500000 } + u64::from(d) * 4096
            );
            pages += 1;
            let f = fs.iter().find(|x| (x.segment, x.bus, x.devfn) == (s, b, d));
            observer(|o| match (f, o) {
                (None, _) => u32::MAX,
                (Some(x), 0) => x.ident,
                (Some(x), 8) => x.classe,
                _ => 0,
            })
        },
    )
    .unwrap();
    assert_eq!((pages, bilan.fonctions, bilan.monofonctions), (498, 2, 2));
    for mauvaises in [[(0, 0, 0), (9, 39, 41)], [(0, 0, 0), (9, 37, 42)]] {
        assert!(
            explorer_plan(&mauvaises, &plan, reg, &fs, |_, _| panic!(
                "lecture sans preuve"
            ))
            .is_err()
        );
    }
}

#[path="rejeu_bar/refus.rs"]
mod refus;

#[test]
fn prevol_usb_exige_un_producteur_unique_et_un_bar_sans_alias(){
    let f=fonction(0,8,0x12348086,0x0c033000);
    let a=(0,0,8);
    let bar=plage(0x20000,0x10000,[0,0,0,8,1,1,16,0]);
    let root=plage(0x10000,0x40000,[0,0,0,0,0,4,0,0]);
    let ok=|t:Vec<u8>|Registre::lire(&t,&exclusions(&t),&[],&[f]).unwrap().bar_usb(a,0x20000,0x10000);
    assert!(ok([bar.clone(),root.clone()].concat()).is_ok());
    assert!(ok(bar.clone()).is_err());
    assert!(ok([bar.clone(),root.clone(),root.clone()].concat()).is_err());
    let mut tiers=bar.clone();tiers[30]=20;
    assert!(ok([bar.clone(),root.clone(),tiers].concat()).is_err());
    let mut traduit=root;
    traduit[9]=1;
    assert!(ok([bar,traduit].concat()).is_err());
}
