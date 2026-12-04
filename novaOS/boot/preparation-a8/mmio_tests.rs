// SPDX-License-Identifier: MIT
#[path = "apertures.rs"]
mod apertures;
#[path = "decodeurs.rs"]
mod decodeurs;
#[path = "ecam_passif.rs"]
mod ecam;
#[path = "../../kernel/src/hardware/physical_dma/lecture.rs"]
mod registres;

use apertures::*;
const PAGE: u64 = 0x218000;

#[test]
fn reserve_chipset_necessite_un_titre_et_une_fenetre_hors_dram() {
    let mut d=[0u8;40];
    d[8..16].copy_from_slice(&PAGE.to_le_bytes());
    d[24]=2;
    assert!(registres::description_chipset(&d,40,PAGE).is_ok());
    assert!(registres::description_efi(&d,40,PAGE).is_err());
    for attribut in [2u64,4,8,16,0x2000,1<<63] {
        d[32..40].copy_from_slice(&attribut.to_le_bytes());
        assert!(registres::description_chipset(&d,40,PAGE).is_err());
    }
    for (t,b,n,ok) in [(0x80000001,0x80000000,4096,true),
        (0x80000000,0xfffff000,4096,true),(0x80000000,0xfffff000,4097,false),
        (0x80000000,0x7ffff000,4096,false),(0,0x80000000,4096,false),
        (0x80000002,0x80000000,4096,false),(0x80000000,u64::MAX,1,false)] {
        assert_eq!(decodeurs::hors_dram_basse(t,b,n).is_ok(),ok);
    }
}

fn annexe(pci: &[(u64, u64)], pi: &[(u64, u64)], exclus: &[(u64, u64)]) -> Vec<u8> {
    let mut v = vec![0; 16];
    v[..8].copy_from_slice(b"NVMMIO01");
    v[8] = pci.len() as u8;
    v[9] = pi.len() as u8;
    v[10] = 1;
    v[12] = exclus.len() as u8;
    for (b, n) in pci.iter().chain(pi).chain(exclus) {
        v.extend(b.to_le_bytes());
        v.extend(n.to_le_bytes());
    }
    v
}
#[test]
fn aperture_independante_necessaire() {
    let v = annexe(&[], &[], &[]);
    let r = Ressources::lire(&v).unwrap();
    assert!(decodeurs::Decodeurs::default().source(PAGE, decodeurs::Portee::Defaut).is_err());
    assert!(attribuer_temoin(PAGE, &[PAGE], r, (PAGE + 4096, 560)).is_err());
    assert!(attribuer_temoin(PAGE, &[PAGE], r, (PAGE, 0xb8)).is_err());
    assert_eq!(
        attribuer_temoin(PAGE, &[PAGE], r, (PAGE, 560)),
        Ok("FlatView Q35 labo")
    );
}
#[test]
fn geometrie_exclusive_et_conflits() {
    let v = annexe(&[], &[(PAGE, 8192)], &[]);
    let r = Ressources::lire(&v).unwrap();
    assert_eq!(attribuer_temoin(PAGE, &[PAGE, PAGE + 4096], r, (PAGE, 560)), Ok("FlatView Q35 labo"));
    for liste in [&[PAGE][..], &[PAGE, PAGE][..], &[PAGE, PAGE + 8192][..]] {
        assert!(attribuer_temoin(PAGE, liste, r, (PAGE, 560)).is_err());
    }
    for v in [
        annexe(&[(PAGE - 7, 8)], &[(PAGE, 4096)], &[]),
        annexe(&[], &[(PAGE, 4096), (PAGE, 4096)], &[]),
        annexe(&[], &[], &[(PAGE + 3910, 2)]),
    ] {
        assert!(
            attribuer_temoin(
                PAGE,
                &[PAGE],
                Ressources::lire(&v).unwrap(),
                (PAGE, 560)
            )
            .is_err()
        );
    }
}
#[test]
fn remise_tronquee_ou_incoherente() {
    for mut d in [
        annexe(&[], &[(u64::MAX, 1)], &[]),
        annexe(&[], &[], &[(0, 0)]),
    ] {
        assert!(Ressources::lire(&d).is_none());
        d.pop();
        assert!(Ressources::lire(&d).is_none());
    }
    let mut d = annexe(&[], &[(PAGE, 4096)], &[]);
    d[10] = 0;
    assert!(Ressources::lire(&d).is_none());
    d[10] = 1;
    d[11] = 1;
    assert!(Ressources::lire(&d).is_none());
}
#[test]
fn decodeurs_actifs_alignes() {
    assert_eq!(ecam_decode(0xb0000001), Some((0xb0000000, 256 << 20)));
    assert_eq!(ecam_decode(0xb0000003), Some((0xb0000000, 128 << 20)));
    for r in [1, 0xc0000000, 0xc0000007, 0xc0100001, 1u64 << 50 | 1] {
        assert_eq!(ecam_decode(r), None);
    }
    assert_eq!(decodeurs::Famille::Skylake.mch(0x1250001), Some(0x1250000));
    assert_eq!(decodeurs::Famille::Skylake.mch(0x1251001), None);
    assert_eq!(vtd_decode(PAGE | 1), Some(PAGE));
    assert_eq!(vtd_decode(PAGE), None);
    assert_eq!(vtd_decode(PAGE | 7), None);
}
#[test]
fn reserve_efi_strictement_limitee_a_ecam() {
    let mut d = [0u8; 40];
    d[8..16].copy_from_slice(&PAGE.to_le_bytes());
    d[24] = 2;
    assert!(registres::description_efi(&d, 40, PAGE).is_err());
    assert!(registres::description_region(&d, 40, PAGE, Some((PAGE, 4096))).is_err());
    assert!(registres::description_region(&d, 40, PAGE, Some((PAGE, 8192))).is_ok());
    d[32] = 8;
    assert!(registres::description_region(&d, 40, PAGE, Some((PAGE, 8192))).is_err());
    d[0] = 7;
    d[32] = 0;
    assert!(registres::description_region(&d, 40, PAGE, Some((PAGE, 8192))).is_err());
}
fn tete(id: u32, suivant: u32) -> u32 {
    id | 0x10000 | (suivant << 20)
}
#[test]
fn acs_capable_et_inactif_puis_actif_sur_modele() {
    let mut mots = [0; 1024];
    mots[64] = 0x120 << 20; // NULL dont le suivant conserve toute sa signification.
    mots[72] = tete(13, 0x140);
    mots[73] = 0x1f;
    mots[80] = tete(15, 0x180);
    mots[81] = 1 << 31;
    mots[96] = tete(19, 0x200);
    mots[97] = 1;
    mots[128] = tete(27, 0);
    mots[129] = 1 << 16;
    let sonder = |m: &[u32]| ecam::lire(&|o| m.get(o / 4).copied()).unwrap();
    assert_eq!(sonder(&mots).acs, Some((31, 0)));
    mots[73] |= 31 << 16;
    let r = sonder(&mots);
    assert_eq!((r.acs, r.supports, r.actifs), (Some((31, 31)), 7, 7));
}
#[test]
fn capacitese_absentes_opaques_inaccessibles_et_instables() {
    assert_eq!(ecam::lire(&|_| Some(0)).unwrap().acs, None);
    assert_eq!(ecam::lire(&|_| None), Err("illisible"));
    assert_eq!(
        ecam::lire(&|_| Some(0x2000d)),
        Err("version non prise en charge")
    );
    assert!(ecam::lire(&|_| Some(tete(0x7f, 0))).unwrap().opaque);
    assert!(ecam::lire(&|_| Some(tete(0, 0x100))).is_err());
    assert!(ecam::lire(&|_| Some(tete(3, 0x104))).is_err());
    assert!(ecam::lire(&|p| Some(if p % 8 == 0 { tete(13, 0x120) } else { 0 })).is_err());
    let passe = std::cell::Cell::new(0);
    assert_eq!(ecam::lire(&|p| {
        if p == 256 {
            passe.set(passe.get() + 1);
            Some(tete(0, if passe.get() == 1 { 0x120 } else { 0x140 }))
        } else {
            Some(0)
        }
    }), Err("instable"));
    let s = std::cell::Cell::new(0);
    assert_eq!(
        ecam::lire(&|_| {
            s.set(s.get() + 1);
            Some(if s.get() == 1 { 0 } else { tete(0x7f, 0) })
        }),
        Err("instable")
    );
}

#[test]
fn mcfg_partielle_et_alias() {
    use geometrie::Plan;
    let b=0xc0000000;
    let dynabook=(b,0,0,88);
    for brut in [b|1,b|3] {
        let plan=Plan::nouveau(&[(0,brut)],[dynabook].into_iter()).unwrap();
        assert_eq!(plan.couverture(0),(1,89,88));
        assert_eq!(plan.page(0,88,255),Ok(0xc58ff000));
        assert!(plan.page(0,89,0).is_err());
    }
    for brut in [b,b|5,b|7,0,0xffff_ffff_fff0_0001] {
        assert!(Plan::nouveau(&[(0,brut)],[dynabook].into_iter()).is_err());
    }
    for e in [(b,1,16,63),(b,0,0,88),(b,1,100,120),(b,0,88,87),
              (0xe0000000,0,88,99),(b+0x100000,0,99,108),
              (u64::MAX-0xfffff,2,0,0),(u64::MAX-0xfffff,2,1,1),(b+1,1,2,3)] {
        assert!(Plan::nouveau(&[(0,b|1)],[dynabook,e].into_iter()).is_err());
    }
}

#[test]
fn mcfg_discontinue_et_multisegment() {
    use geometrie::Plan;
    let m=[(0xc0000000,0,32,88),(0xe0000000,7,32,255),
           (0xc0000000,0,0,15),(0x80000000,0,160,180)];
    let d=[(0,0xc0000001),(7,0xe0000001),(0,0x80000001)];
    let p=Plan::nouveau(&d,m.into_iter()).unwrap();
    assert!(p.complet());
    assert_eq!(p.couverture(0),(3,94,180));
    // Vérifier chaque bus et les deux pages extrêmes de chaque bus.
    for s in [0,1,7] {
        for b in 0..=255u8 {
            let base=match (s,b) {
                (0,0..=15|32..=88)=>Some(0xc0000000u64),
                (0,160..=180)=>Some(0x80000000),
                (7,32..=255)=>Some(0xe0000000),
                _=>None,
            };
            for df in [0,255u8] {
                assert_eq!(p.page(s,b,df).ok(),base.map(|a|a+(u64::from(b)<<20)+(u64::from(df)<<12)));
            }
        }
    }
    let partiel=Plan::nouveau(&d[..1],m.into_iter()).unwrap();
    assert!(!partiel.complet());
    assert!(partiel.page(7,32,0).is_err() && partiel.page(0,160,0).is_err());
    assert!(Plan::nouveau(&[(0,d[0].1),(7,d[0].1)],m.into_iter()).is_err());
}

#[test]
fn raw_vt_bars_must_agree_before_decoding() {
    let v = 0xfed91001;
    let lire = |a: [u64; 2], b: [u64; 2]| decodeurs::Decodeurs::lire(decodeurs::Famille::Skylake, &a, &b);
    let ok = lire([0,v], [0,v]).unwrap();
    assert!(ok.contient(v-1));
    assert_eq!(ok.nombre(), 1);
    for (a, b) in [([2, v], [4, v]), ([3, v], [3, v]), ([v, v], [v, v]),
                    ([1, v], [1, v]), ([v, 0], [0, v])] {
        assert!(lire(a,b).is_err());
    }
}

#[test]
fn familles_revisions_et_apertures_du_pont() {
    use decodeurs::{famille, disponible, voisin, Famille::*};
    for (id, rev, f) in [(0x19108086,7,Skylake),(0x9a148086,1,TigerLake),(0x29c08086,0,Q35)] {
        assert_eq!(famille(id,0x06000000|rev), Ok(f));
        assert!(famille(id,0x060000ff).is_err());
        assert!(famille(id,0x06000080).is_err());
        assert!(famille(id,0x06040000|rev).is_err());
    }
    assert!(famille(0x19101234,0x06000007).is_err());
    assert_eq!(Q35.offsets(), &[]);
    assert_eq!(Skylake.mch(0x72008001), Some(0x72008000));
    assert_eq!(TigerLake.mch(0x72008001), None);
    assert_eq!(TigerLake.mch(0x72010001), Some(0x72010000));
    assert_eq!(Skylake.etendue_mch(),0x8000);
    assert_eq!(TigerLake.etendue_mch(),0x20000);
    assert!(disponible(0,0).is_ok());
    for (a,b) in [(0,1),(u32::MAX,u32::MAX),(1<<23,1<<23)] { assert!(disponible(a,b).is_err()); }
    assert_eq!(voisin(0x72008001), Ok(Some(0x72008000)));
    assert!(voisin(0x72008007).is_err());
}

#[test]
fn sept_moteurs_avec_mots_hauts_et_portees_distinctes() {
    use decodeurs::{Decodeurs, Famille, portee, Portee::*};
    let raw = [0x1_22101001, 0x2_22101001, 0x1_34343001, 0x1_40001001, 0x1_40003001, 0x1_40005001, 0x1_40007001];
    let roles = [Graphique, Defaut, Ipu, Thunderbolt(0), Thunderbolt(1), Thunderbolt(2), Thunderbolt(3)];
    for f in [Famille::Skylake, Famille::TigerLake] {
        let n = f.offsets().len();
        let d = Decodeurs::lire(f,&raw[..n],&raw[..n]).unwrap();
        assert_eq!(d.nombre(),n);
        for (i,&reg) in raw[..n].iter().enumerate() {
            for (j,&role) in roles.iter().enumerate() {
                assert_eq!(d.source(reg-1,role).is_ok(),i==j);
            }
            assert!(d.source((reg-1)&0xffff_ffff,roles[i]).is_err());
        }
    }
    assert_eq!(portee(true,None), Defaut);
    assert_eq!(portee(false,Some((1,2,0))),Graphique);
    assert_eq!(portee(false,Some((1,5,0))),Ipu);
    for f in 0..4 { assert_eq!(portee(false,Some((2,7,f))),Thunderbolt(f)); }
    for p in [None, Some((1,7,0)), Some((2,7,4)), Some((1,2,1))] { assert_eq!(portee(false,p),Autre); }
    for i in 0..7 {
        let mut bad = raw;
        bad[i] ^= 1<<32;
        assert!(Decodeurs::lire(Famille::TigerLake,&raw,&bad).is_err());
        bad[i] = raw[(i+1)%7];
        assert!(Decodeurs::lire(Famille::TigerLake,&bad,&bad).is_err());
        bad[i] = raw[i] | 2;
        assert!(Decodeurs::lire(Famille::TigerLake,&bad,&bad).is_err());
        bad[i] = raw[i]-1;
        assert!(Decodeurs::lire(Famille::TigerLake,&bad,&bad).unwrap().source(raw[i]-1,roles[i]).is_err());
    }
    assert!(Decodeurs::lire(Famille::TigerLake,&raw[..2],&raw[..2]).is_err());
}

#[test]
fn exclusion_des_fenetres_et_reservation_sans_identite() {
    use decodeurs::{Decodeurs, Famille, reservation};
    let raw = [PAGE|1, 0];
    let d = Decodeurs::lire(Famille::Skylake, &raw, &raw).unwrap();
    let mch = (0x12340000,0x8000);
    assert!(d.exclure_voisin(PAGE|1,4096,mch).is_err());
    assert!(d.exclure_voisin((PAGE & !0x3fff)|1,0x4000,mch).is_err());
    assert!(d.exclure_voisin(mch.0+1,0x4000,mch).is_err());
    assert!(d.exclure_voisin(mch.0+mch.1+1,4096,mch).is_ok());
    assert!(d.exclure_voisin(3,4096,mch).is_err());
    let v = annexe(&[], &[], &[]);
    let mut r = Ressources::lire(&v).unwrap();
    assert!(reservation(PAGE,false,r).is_err());
    assert!(reservation(PAGE,true,r).is_ok());
    r.pi_complet = false;
    assert!(reservation(PAGE,true,r).is_err());
    for ranges in [vec![(PAGE+1024,4096)],vec![(PAGE-4096,8191)],vec![(PAGE-4096,8192),(PAGE,4096)]] {
        let v = annexe(&[],&ranges,&[]);
        assert!(reservation(PAGE,true,Ressources::lire(&v).unwrap()).is_err());
    }
    let v = annexe(&[], &[(PAGE-4096,16384)], &[]);
    assert!(reservation(PAGE,false,Ressources::lire(&v).unwrap()).is_ok());
    assert!(Decodeurs::default().source(PAGE,decodeurs::Portee::Graphique).is_err());
}


#[test]
fn rmrr_et_controleurs_a_la_frontiere_du_feuillet() {
    use decodeurs::exclure_acpi;
    assert!(exclure_acpi(PAGE, &[PAGE-4096..PAGE], [(PAGE+4096,4096)].into_iter()).is_ok());
    for r in [(PAGE+4095,1),(PAGE-1,2),(PAGE,4096),(u64::MAX,1)] {
        assert!(exclure_acpi(PAGE, &[], [r].into_iter()).is_err());
    }
    assert!(exclure_acpi(PAGE, &[PAGE+4095..PAGE+4097], core::iter::empty()).is_err());
    assert!(exclure_acpi(u64::MAX, &[], core::iter::empty()).is_err());
}

#[test]
fn la_carte_efi_ne_peut_pas_transformer_la_ram_en_aperture() {
    let page = 0x1_22101000u64;
    let valeurs = [page|1,0];
    let d = decodeurs::Decodeurs::lire(decodeurs::Famille::Skylake,&valeurs,&valeurs).unwrap();
    let mut desc = [0u8; 40];
    desc[8..16].copy_from_slice(&page.to_le_bytes());
    desc[24] = 1;
    desc[32] = 1;
    let r = annexe(&[], &[(page,4096)], &[]);
    let preuve = Ressources::lire(&r).unwrap();
    let lire = |carte: &[u8]| {
        d.source(page, decodeurs::Portee::Graphique)?;
        decodeurs::reservation(page,registres::description_efi(carte,40,page)?.is_some(),preuve)
    };
    for typ in [1,2,3,4,5,6,7,9,10] {desc[0]=typ; assert!(lire(&desc).is_err());}
    desc[0]=11;
    assert!(lire(&desc).is_ok());
    assert!(lire(&[desc,desc].concat()).is_err());
}
