// SPDX-License-Identifier: MIT
//! Tests du décodeur effectivement inclus dans le noyau passif.
extern crate alloc;
#[path = "rapport.rs"]
mod rapport;
mod origines_tests;

fn page() -> [u8; 4096] {
    let mut p = [0; 4096];
    p[..8].copy_from_slice(b"NOVA8PCI");
    p[8..12].copy_from_slice(&[1, 1, 1, 0]);
    p[80 + 4..80 + 8].copy_from_slice(&0x10d38086u32.to_le_bytes());
    p
}

#[test]
fn registre_pci_08_separe_classe_sous_classe_interface_et_revision() {
    for (registre, classe, stockage) in [
        (0x010601f1u32, 0x010601, true), // SATA AHCI, révision non nulle
        (0x01080200, 0x010802, true),    // NVMe
        (0x02010101, 0x020101, false),   // sous-classe 01 hors stockage
        (0x06040002, 0x060400, false),   // pont PCI
    ] {
        let mut p = page();
        p[88..92].copy_from_slice(&registre.to_le_bytes());
        let f = rapport::lire(&p).unwrap().fonctions[0];
        assert_eq!(f.classe, registre);
        assert_eq!(f.classe_pci(), classe);
        assert_eq!(f.est_stockage(), stockage);
    }
}

#[test]
fn remise_bornee_sans_serie_et_confiance_explicite() {
    let mut p = page();
    p[12..18].copy_from_slice(b"Temoin");
    assert!(rapport::lire(&p[..4095]).is_err());
    let r = rapport::lire(&p).unwrap();
    assert!(r.secure);
    assert_eq!(r.modele, Some("Temoin"));
    assert_eq!(r.fonctions[0].ident, 0x10d38086);
    p[8] = 2;
    assert!(!rapport::lire(&p).unwrap().secure);
    p[8] = 0;
    assert!(rapport::lire(&p).is_err());
}

#[test]
fn fonctions_dupliquees_pont_ambigu_ou_inventaire_tronque() {
    let mut p = page();
    p[10] = 2;
    p.copy_within(80..96, 96);
    assert!(rapport::lire(&p).is_err());
    p[10] = 1;
    p[92] = 1;
    p[94] = 2;
    p[95] = 1;
    assert!(rapport::lire(&p).is_err());
    p[95] = 2;
    assert_eq!(rapport::lire(&p).unwrap().fonctions[0].pont, Some((2, 2)));
    p[9] = 0;
    assert!(rapport::lire(&p).is_err());
}

#[test]
fn comptage_excessif_identite_invalide_et_modele_hors_bornes() {
    for n in [0u16, 252, 65535] {
        let mut p = page();
        p[10..12].copy_from_slice(&n.to_le_bytes());
        assert!(rapport::lire(&p).is_err());
    }
    let mut p = page();
    p[84..86].fill(0xff);
    assert!(rapport::lire(&p).is_err());
    for bytes in [[0xff; 64], [b'A'; 64]] {
        let mut p = page();
        p[12..76].copy_from_slice(&bytes);
        assert!(rapport::lire(&p).is_err());
    }
}

#[test]
fn releve_optionnel_uniquement_sur_fonction_ethernet() {
    let mut p = page();
    p[88..92].copy_from_slice(&0x02000042u32.to_le_bytes());
    assert_eq!(rapport::lire(&p).unwrap().fonctions[0].config_eth, None);
    p[93..96].copy_from_slice(&[0x87, 0x84, 0x85]);
    let nic = rapport::lire(&p).unwrap().fonctions[0];
    assert_eq!(nic.config_eth, Some([7, 0x84, 0x85]));
    assert_eq!(nic.pont, None);
    p[88..92].copy_from_slice(&0x01060142u32.to_le_bytes());
    assert_eq!(rapport::lire(&p).unwrap().fonctions[0].config_eth, None);
    p[92..96].copy_from_slice(&[1, 0, 1, 7]);
    assert_eq!(rapport::lire(&p).unwrap().fonctions[0].pont, Some((1, 7)));
}

#[test]
fn annexe_pcie_liee_a_la_fonction_et_versions_anterieures() {
    let mut p = page();
    p[88..92].copy_from_slice(&0x02000003u32.to_le_bytes());
    assert!(rapport::lire(&p).unwrap().fonctions[0].pcie.is_none());
    p[76..80].copy_from_slice(&0x4d440101u32.to_le_bytes());
    p[102..108].copy_from_slice(&[2,4,0,1,7,3]);
    p[108..112].copy_from_slice(&[31,0,29,0]);
    let o = rapport::lire(&p).unwrap().fonctions[0].pcie.unwrap();
    assert_eq!((o.acs,o.commande,o.disponibles,o.actifs), (Some((31,29)),4,7,3));
    let mut v3=p;
    v3[77]=3;
    assert!(rapport::lire(&v3).unwrap().ressources.is_none());
    v3[112..120].copy_from_slice(b"NVMMIO01");
    assert!(rapport::lire(&v3).unwrap().ressources.is_some());
    for (offset, val) in [(96,1),(98,1),(100,1),(102,0),(103,8),(105,2),(107,8),(76,0),(77,4)] {
        let mut c = p; c[offset]=val;
        assert!(rapport::lire(&c).is_err());
    }
}

#[test]
fn annexe_v2_partielle_ne_transmet_aucun_attribut_etendu() {
    let mut p = page();
    p[88..92].copy_from_slice(&0x02000003u32.to_le_bytes());
    p[76..80].copy_from_slice(&0x4d440201u32.to_le_bytes());
    for etat in 3..=5 {
        p[102..105].copy_from_slice(&[etat, 4, 9]);
        let o = rapport::lire(&p).unwrap().fonctions[0].pcie.unwrap();
        assert_eq!((o.etat,o.commande,o.type_port,o.acs), (etat,4,9,None));
        for n in 105..112 {
            p[n] = 1;
            assert!(rapport::lire(&p).is_err());
            p[n] = 0;
        }
    }
}

#[test]
fn lecture_du_pont_survit_au_refus_sans_accorder_le_mmio() {
    let mut r=vec![0u8;152];
    r[..8].copy_from_slice(b"NVPCIR02");
    r[8..12].copy_from_slice(&[2,1,1,0]);
    r[80..84].copy_from_slice(&152u32.to_le_bytes());
    r[88]=15; r[90]=2; r[95]=0x14;
    r[96..104].copy_from_slice(&0x8000000000000003u64.to_le_bytes());
    r[104..112].copy_from_slice(&0xc0000001u64.to_le_bytes());
    r[120]=4;
    let r2=rapport::lire(&r).unwrap();
    let d=r2.diagnostic.unwrap();
    assert_eq!((d.operation(),d.detail,d.pcie),("GetBarAttributes",2,0xc0000001));
    assert!(r2.ressources.is_none());
    for phase in [16,18] {
        let mut erreur=r.clone();
        erreur[88]=phase;
        erreur.extend_from_slice(b"NVDERR01");
        for v in [4u64, 0, 0x10079] { erreur.extend_from_slice(&v.to_le_bytes()); }
        let taille=erreur.len() as u32;
        erreur[80..84].copy_from_slice(&taille.to_le_bytes());
        let lu=rapport::lire(&erreur).unwrap();
        assert_eq!(lu.diagnostic.unwrap().brut,Some([4,0,0x10079]));
        assert!(lu.ressources.is_none());
        if phase==16 {
            let mut spi=erreur.clone();
            spi[123]=12;
            for x in [0xf0000000u64,0xd0000000,4096,2,0] { spi.extend_from_slice(&x.to_le_bytes()); }
            let n=spi.len() as u32;
            spi[80..84].copy_from_slice(&n.to_le_bytes());
            let lu=rapport::lire(&spi).unwrap();
            assert!(lu.ressources.is_none());
            assert_eq!(lu.diagnostic.unwrap().route_spi.unwrap()[1],0xd0000000);
            let mut pont=spi.clone();
            pont.extend_from_slice(b"NVHBRO01");
            for v in [0x800000u64,0x12001,0x34001] { pont.extend_from_slice(&v.to_le_bytes()); }
            let n=pont.len() as u32;
            pont[80..84].copy_from_slice(&n.to_le_bytes());
            let recu=rapport::lire(&pont).unwrap();
            assert!(recu.ressources.is_none());
            assert_eq!(recu.diagnostic.unwrap().pont_efi,Some([0x800000,0x12001,0x34001]));
            let fin=pont.len();
            pont[fin-32]^=1;
            assert!(rapport::lire(&pont).is_err());
            *spi.last_mut().unwrap()=1;
            assert!(rapport::lire(&spi).is_err());
        }
        erreur[88]=17;
        assert!(rapport::lire(&erreur).is_err());
        erreur[88]=phase; erreur[124]=1;
        assert!(rapport::lire(&erreur).is_err());
    }
    r[124]=1;
    assert!(rapport::lire(&r).is_err());
    r[124]=0; r[88]=0; r[90]=0; r[95]=0;r[96..104].fill(0);
    r[124..128].copy_from_slice(&300u32.to_le_bytes());
    r.resize(152+300*16,0);
    let taille=r.len() as u32;
    r[80..84].copy_from_slice(&taille.to_le_bytes());
    for (i,p) in r[152..].chunks_exact_mut(16).enumerate() {
        p[..8].copy_from_slice(&(4096*i as u64).to_le_bytes());
        p[8..].copy_from_slice(&4096u64.to_le_bytes());
    }
    assert_eq!(rapport::lire(&r).unwrap().ressources.unwrap().pci.len(),4800);
    r.pop();assert!(rapport::lire(&r).is_err());
}

#[test]
fn exclusion_fixe_prime_sur_les_fenetres_et_ne_deborde_pas() {
    let mut r=vec![0u8;224];
    r[..8].copy_from_slice(b"NVPCIR02");
    r[8..12].copy_from_slice(&[2,1,1,0]);
    r[76..80].copy_from_slice(&0x46590001u32.to_le_bytes());
    r[80..84].copy_from_slice(&224u32.to_le_bytes());
    r[124]=1;
    r[139]=0xfd;
    r[140..144].copy_from_slice(&0xa0a48086u32.to_le_bytes());
    r[144..148].copy_from_slice(&0x0c800020u32.to_le_bytes());
    r[152..160].copy_from_slice(&0xfe010000u64.to_le_bytes());
    r[160..168].copy_from_slice(&4096u64.to_le_bytes());
    r[168..176].copy_from_slice(&0xfe010000u64.to_le_bytes());
    r[176..180].copy_from_slice(&0xfe010000u32.to_le_bytes());
    r[180]=2; r[185]=0xfd;
    r[192..200].copy_from_slice(b"NVSTAT01");
    for i in [200,204,208,212] { r[i]=1; }
    let res=rapport::lire(&r).unwrap().ressources.unwrap();
    assert!(res.conflit_fixe(0xfe010100,0xfe010110));
    assert!(res.conflit_fixe(0xfe00ffff,0xfe010001));
    assert!(!res.conflit_fixe(0xfe011000,0xfe012000));
    for page in [0xe0000,0xff000,0xff000000,0xffb80000,0xfffff000] {
        assert!(res.conflit_fixe(page,page+4096));
    }
    for page in [0xdf000,0x100000,0xfefff000,0x100000000] {
        assert!(!res.conflit_fixe(page,page+4096));
    }
    for (i,v) in [(200,2),(152,1),(188,1),(185,0xfc),(139,0xfb),(212,0)] {
        let mut faux=r.clone(); faux[i]=v;
        assert!(rapport::lire(&faux).is_err());
    }
    r[180]=0; // MSE inactif : conserver exactement la même exclusion.
    assert!(rapport::lire(&r).unwrap().ressources.unwrap().conflit_fixe(0xfe010000,0xfe011000));
    // Une erreur GCD survenue après le SPI conserve les faits pour la photo.
    r[88]=18; r[90]=3; r[124]=0; r.drain(152..168);
    r[80..84].copy_from_slice(&208u32.to_le_bytes());
    let partiel=rapport::lire(&r).unwrap();
    assert!(partiel.ressources.is_none());
    assert_eq!(partiel.fixes_observees.len(),24);
}
