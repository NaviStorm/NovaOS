// SPDX-License-Identifier: MIT
#[path = "registres.rs"]
mod registres;
use registres::{bar_vif, observer};

fn conf(off: usize) -> Option<u32> {
    match off {
        4 => Some(6),
        16 => Some(0x80000004),
        20 => Some(0),
        _ => None,
    }
}
const BAR: (u64, u64, u64) = (0x80000000, 0x80000000, 0x4000);
#[test]
fn bar0_provenance_geometrie_perte_de_decodage() {
    assert_eq!(bar_vif(&conf, BAR), Ok(BAR.0));
    for b in [
        (0, BAR.1, BAR.2),
        (BAR.0, BAR.1 + 4096, BAR.2),
        (BAR.0, BAR.1, 16),
        (BAR.0, BAR.1, 0x5000),
    ] {
        assert!(bar_vif(&conf, b).is_err());
    }
    for (off, v) in [
        (4, 4),
        (16, 1),
        (16, 0x8000000c),
        (16, 0x80000006),
        (20, 1),
        (20, u32::MAX),
    ] {
        assert!(bar_vif(&|o| if o == off { Some(v) } else { conf(o) }, BAR).is_err());
    }
    let haut = std::cell::Cell::new(0);
    assert!(
        bar_vif(
            &|o| if o == 20 {
                let n = haut.get();
                haut.set(n + 1);
                Some(n)
            } else {
                conf(o)
            },
            BAR
        )
        .is_err()
    );
}

const EFI: [u32; 7] = [0x1000040, 0x02000008, 1, 0, 0, 0, 0];
fn regs() -> [u32; 1024] {
    let mut m = [0; 1024];
    m[0] = EFI[0];
    m[1] = EFI[1];
    m[0x44 / 4] = 1;
    m[0x440 / 4] = 1;
    m
}
#[test]
fn arret_et_connexion_ne_donnent_aucune_autorite() {
    let m = regs();
    let v = observer(|o| Some(m[o / 4]), EFI).unwrap();
    assert_eq!((v.halt, v.connectes, v.ports), (true, 1, 2));
    assert_eq!(v.obstacle(), "drainage et incarnation sans preuve continue");
    assert!(observer(|o| (o != 0x34 + 0x40).then(|| m[o / 4]), EFI).is_err());
}
#[test]
fn proprietaire_smi_anneaux_contextes_interruptions_et_perte_de_presence() {
    let verifier = |m: [u32; 1024], texte| {
        assert_eq!(observer(|o| Some(m[o / 4]), EFI).unwrap().obstacle(), texte)
    };
    for (off, v, motif) in [
        (0x40, 1, "controleur ou anneau actif"),
        (0x58, 8, "controleur ou anneau actif"),
        (0x70, 64, "contextes ou interruption herites"),
        (0x74, 1, "contextes ou interruption herites"),
        (0x44, 9, "contextes ou interruption herites"),
        (0x440, 0, "presence ou continuite USB perdue"),
        (0x440, 1 | (1 << 17), "presence ou continuite USB perdue"),
        (0x450, 1 << 21, "presence ou continuite USB perdue"),
    ] {
        let mut m = regs();
        m[off / 4] = v;
        verifier(m, motif);
    }
    for (legs, smi, motif) in [
        (1 << 16, 0, "semaphore BIOS occupe"),
        (0, 0, "semaphore OS non acquis"),
        (1 << 24, 1 << 13, "SMI legacy arme"),
    ] {
        let mut m = regs();
        m[4] = 0x20 << 16;
        m[32] = 1 | legs;
        m[33] = smi;
        verifier(m, motif);
    }
}
#[test]
fn fenetre_bornee_capacites_instables_ou_dupliquees() {
    let mut m = regs();
    for dir in [1, 1024, 65535] {
        m[4] = dir << 16;
        assert!(observer(|o| Some(m[o / 4]), EFI).is_err());
    }
    m[4] = 0x20 << 16;
    m[32] = 0x201;
    m[34] = 1;
    assert!(observer(|o| Some(m[o / 4]), EFI).is_err());
    m = regs();
    let mut e = EFI;
    e[1] = 0xff000008;
    m[1] = e[1];
    assert!(
        observer(
            |o| {
                assert!(o < 4096);
                Some(m[o / 4])
            },
            e
        )
        .is_err()
    );
    let compteur = std::cell::Cell::new(0);
    m = regs();
    assert!(
        observer(
            |o| {
                if o == 0 {
                    compteur.set(compteur.get() + 1);
                }
                Some(m[o / 4] + u32::from(o == 0 && compteur.get() > 1))
            },
            EFI
        )
        .is_err()
    );
}
#[test]
fn pairs_absents_sriov_bar_reconfigure_ou_rom_active() {
    use registres::verifier_pair;
    let mut m = [0; 1024];
    m[0] = 0x12348086;
    m[2] = 0x01060131;
    m[4] = 0x98100000;
    m[1] = 1 << 20;
    m[13] = 0x40;
    m[16] = 0x10;
    let mut p = [0; 14];
    p[0] = 16;
    p[1] = m[0];
    p[2] = m[2];
    p[5] = m[4];
    assert!(verifier_pair(16, Some(&p), (BAR.0, BAR.2), |o| m[o / 4]).is_ok());
    assert!(verifier_pair(16, None, (BAR.0, BAR.2), |_| u32::MAX).is_ok());
    assert!(verifier_pair(16, None, (BAR.0, BAR.2), |o| m[o / 4]).is_err());
    for (i, v) in [
        (0, 0),
        (1, 2),
        (4, 0x99000000),
        (12, 1),
        (64, 0x10010),
        (64, 0x10015),
        (64, 0x10010001),
        (64, u32::MAX),
    ] {
        let mut x = m;
        x[i] = v;
        assert!(
            verifier_pair(16, Some(&p), (BAR.0, BAR.2), |o| x[o / 4]).is_err(),
            "registre {i:x}"
        );
    }
    m[1] = 1 << 20;
    m[13] = 0x40;
    m[16] = 0x14;
    assert!(verifier_pair(16, Some(&p), (BAR.0, BAR.2), |o| m[o / 4]).is_err());
    let mut conventionnel = m;
    conventionnel[16] = 1;
    conventionnel[64] = u32::MAX;
    assert!(
        verifier_pair(16, Some(&p), (BAR.0, BAR.2), |o| {
            assert!(o < 256);
            conventionnel[o / 4]
        })
        .is_ok()
    );
    m[16] = 0x4001;
    assert!(verifier_pair(16, Some(&p), (BAR.0, BAR.2), |o| m[o / 4]).is_err());
}
#[test]
fn capacites_protocole_avant_caplength_et_recouvrement_operationnel() {
    let mut m = regs();
    m[4] = 8 << 16;
    m[8] = (4 << 8) | 2;
    m[12] = 2;
    assert!(observer(|o| Some(m[o / 4]), EFI).is_ok());
    m[8] = (1 << 8) | 2;
    assert!(observer(|o| Some(m[o / 4]), EFI).is_err());
    m[4] = 15 << 16;
    m[15] = 1;
    assert!(observer(|o| Some(m[o / 4]), EFI).is_err());
    m[4] = 16 << 16;
    assert!(observer(|o| Some(m[o / 4]), EFI).is_err());
}
#[test]
fn interrupteur_lecture_bornee_sans_suivre_les_pointeurs() {
    use registres::interrupteur;
    let mut m = [0; 8];
    m[0] = 3;
    m[2] = 2;
    m[4] = 64;
    m[6] = 8;
    m[7] = 3;
    let x = interrupteur(|o| Some(m[o / 4])).unwrap();
    assert!(
        x.active && x.en_attente && x.table_configuree && x.dequeue_configure && x.gestion_en_cours
    );
    assert_eq!(x.segments, 2);
    m[2] = 1 << 16;
    assert!(interrupteur(|o| Some(m[o / 4])).is_err());
    m[2] = 2;
    assert!(interrupteur(|o| (o != 28).then(|| m[o / 4])).is_err());
}

#[test]
fn pont_positif_et_fenetre_aval_sans_alias_avec_le_bar_racine() {
    let mut m = [0u32; 1024];
    m[0] = 0x1234_8086;
    m[2] = 0x0604_0002;
    m[3] = 1 << 16;
    m[6] = 0x0001_0100;
    m[8] = 0x8020_8020; // 1 Mio au-dessus du BAR de la cible.
    m[9] = 0x8001_8001;
    m[10] = 1;
    m[11] = 1; // Fenêtre préchargeable au-dessus de 4 Gio.
    let mut p = [0; 14];
    p[0] = 16;
    p[1] = m[0];
    p[2] = m[2];
    p[3] = 1;
    p[7] = m[6];
    p[8] = m[8];
    p[9] = m[9];
    p[12] = m[10];
    p[13] = m[11];
    let verifie = |p: &[u32; 14], m: &[u32; 1024]| {
        registres::verifier_pair(16, Some(p), (BAR.0, BAR.2), |o| m[o / 4])
    };
    assert!(verifie(&p, &m).is_ok());
    for (i, v) in [
        (6, 0x0000_0100),
        (8, 0x8000_8000),
        (9, 0x8000_8000),
        (9, 0x8002_8002),
        (15, 0x080000),
        (15, 0x400000),
    ] {
        let mut x = m;
        x[i] = v;
        let mut q = p;
        match i {
            6 => q[7] = v,
            8 => q[8] = v,
            9 => q[9] = v,
            15 => q[10] = v >> 16,
            _ => unreachable!(),
        };
        assert!(verifie(&q, &x).is_err(), "registre {i:x}");
    }
    let mut x = m;
    x[10] = 0;
    x[11] = 0;
    assert!(verifie(&p, &x).is_err());
    x = m;
    x[9] = 0x0001fff1;
    x[10] = u32::MAX;
    x[11] = 0;
    let mut vide = p;
    vide[9] = x[9];
    vide[12] = x[10];
    vide[13] = x[11];
    assert!(verifie(&vide, &x).is_ok());
    x[11] = u32::MAX;
    vide[13] = x[11];
    assert!(verifie(&vide, &x).is_err());
    x = m;
    x[14] = 1;
    assert!(verifie(&p, &x).is_err());
    x = m;
    x[2] = 0x06040101;
    p[2] = x[2];
    assert!(verifie(&p, &x).is_err());
}
