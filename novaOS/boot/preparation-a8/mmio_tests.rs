// SPDX-License-Identifier: MIT
#[path = "apertures.rs"]
mod apertures;
#[path = "ecam_passif.rs"]
mod ecam;
#[path = "../../kernel/src/hardware/physical_dma/lecture.rs"]
mod registres;

use apertures::*;
const PAGE: u64 = 0x218000;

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
    assert!(attribuer(PAGE, &[PAGE], r, None).is_err());
    assert!(attribuer(PAGE, &[PAGE], r, Some((PAGE + 4096, 560))).is_err());
    assert!(attribuer(PAGE, &[PAGE], r, Some((PAGE, 0xb8))).is_err());
    assert_eq!(
        attribuer(PAGE, &[PAGE], r, Some((PAGE, 560))),
        Ok("FlatView Q35 labo")
    );
}
#[test]
fn geometrie_exclusive_et_conflits() {
    let v = annexe(&[], &[(PAGE, 8192)], &[]);
    let r = Ressources::lire(&v).unwrap();
    assert_eq!(attribuer(PAGE, &[PAGE, PAGE + 4096], r, None), Ok("PI GCD"));
    for liste in [&[PAGE][..], &[PAGE, PAGE][..], &[PAGE, PAGE + 8192][..]] {
        assert!(attribuer(PAGE, liste, r, None).is_err());
    }
    for v in [
        annexe(&[(PAGE - 7, 8)], &[(PAGE, 4096)], &[]),
        annexe(&[], &[(PAGE, 4096), (PAGE, 4096)], &[]),
        annexe(&[], &[], &[(PAGE + 3910, 2)]),
    ] {
        assert!(
            attribuer(
                PAGE,
                &[PAGE],
                Ressources::lire(&v).unwrap(),
                Some((PAGE, 560))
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
    assert_eq!(mch_decode(0x1250001), Some(0x1250000));
    assert_eq!(mch_decode(0x1251001), None);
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
    let b=0xc0000000;
    for mib in [128,256] {
        assert_eq!(bus_annonces(b,mib<<20,[(b,0,0,88)].into_iter()),Ok(88));
    }
    assert!(bus_annonces(b,64<<20,[(b,0,0,88)].into_iter()).is_err());
    assert_eq!(bus_annonces(0xe0000000,256<<20,[(0xe0000000,0,0,255)].into_iter()),Ok(255));
    for e in [(b,1,16,63),(b,0,0,88),(b,1,100,120),(b,0,88,87)] {
        assert!(bus_annonces(b,256<<20,[(b,0,0,88),e].into_iter()).is_err());
    }
    assert!(bus_annonces(b,256<<20,[(b+0x100000,0,0,88)].into_iter()).is_err());
}

#[test]
fn raw_vt_bars_must_agree_before_decoding() {
    let v = 0xfed91001;
    assert_eq!(decodeurs_stables([0, v], [0, v]), Ok([None, Some(v-1)]));
    for (a, b) in [([2, v], [4, v]), ([3, v], [3, v]), ([v, v], [v, v]),
                    ([1, v], [1, v]), ([v, 0], [0, v])] {
        assert!(decodeurs_stables(a,b).is_err());
    }
}
