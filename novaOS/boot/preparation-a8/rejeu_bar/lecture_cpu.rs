// SPDX-License-Identifier: MIT
//! Les seules valeurs ajoutées au relevé PEG sont signalées ci-dessous.
//! Même mappeur et même admission que le noyau, avec un bus en RAM.
use super::*;

fn ecrire(p: u64, v: u32) {
    heap::M.with_borrow_mut(|m| {
        let x = &mut m.space.pages.get_mut(&(p & !4095)).unwrap()[((p & 4095) / 8) as usize];
        let s = (p & 4) * 8;
        *x = (*x & !(0xffff_ffffu64 << s)) | (u64::from(v) << s);
    });
}

pub(super) fn verifier(obs: &mmio::Observation<'_>, h: &mmio::Pont, ecam: u64, roles: &[Portee], origines: &[u8]) {
    let port = ecam + (8 << 12);
    let gpu = ecam + (1 << 20);
    let ancien = heap::M.with_borrow(|m| [*m.space.pages[&port], *m.space.pages[&gpu]]);
    for ligne in include_str!("peg.pci")
        .lines()
        .filter(|l| !l.starts_with('#'))
    {
        let mut s = ligne.split_whitespace();
        let p = match id(s.next().unwrap()) {
            (0, 8) => port,
            (1, 0) => gpu,
            _ => panic!(),
        };
        for w in s {
            let (o, v) = w.split_once('=').unwrap();
            ecrire(p + x(o), x(v) as u32);
        }
    }
    // +3c du pont issu du préfixe EFI historique msi.pci. Le dernier
    // en-tête +900 est ABSENT de 5696/97. L1 PM terminal simulé ici.
    ecrire(port + 60, 0x001001ff);
    ecrire(gpu + 0x900, 0x1001e);
    if let Some(path) = std::env::var_os("NOVA_FIXTURE_R05") {
        fixture_r05::exporter(path, obs, roles, origines);
    }
    let role = |p| {
        obs.unites
            .unites
            .iter()
            .position(|&a| a == p)
            .map(|i| roles[i])
            .ok_or("role")
    };
    let pages = [0xfed91000, 0xfed90000];
    let lot = |r: &mmio::Observation<'_>| {
        let d = r.decodeurs_vtd(h);
        let mut lot = pages.map(|p| (p, Err("absent")));
        r.lot_drhd(Some(h), d, &mut lot, role);
        lot
    };
    let captures = || heap::M.with_borrow(|m| m.space.lectures.len());
    let debut = captures();
    let r = mmio::Observation {
        traces: &mmio::Traces::default(),
        ..*obs
    };
    let veto = "VSEC NVIDIA | effets et ressources GM107 non prouves";
    assert_eq!(r.recenser(h).unwrap_err(), veto);
    assert!(
        r.traces.lecture_seule(),
        "{:?} {:?}",
        r.traces.obstacle_lien.get(),
        r.traces.refus_pci.get()
    );
    let l = r.traces.limite.get().unwrap();
    assert_eq!(
        l.fenetres,
        [(0xde000000, 0xdf100000), (0xc0000000, 0xd2000000)]
    );
    for (a, b) in l.fenetres {
        for (p, n) in [
            (a - 1, 2),
            (a, 1),
            (b - 1, 1),
            (u64::MAX, 1),
            (b, 0),
            (0xa0000, 4096),
        ] {
            assert!(l.exclure(p, n).is_err());
        }
        l.exclure(b, 1).unwrap();
    }
    let observations = lot(&r);
    for &(p, ref v) in &observations {
        let (_, v) = v.as_ref().unwrap_or_else(|e| panic!("{p:x} {e}"));
        assert_eq!((v.version, v.cap), (16, 0x1234));
    }
    assert_eq!(r.traces.veto_materiel(), Some(veto));
    let pf = obs.fonctions.iter().find(|f| f.bus == 1).unwrap();
    assert!(r.decrire_pcie(h, pf).is_err());
    assert!(r.config(h, pf, |_| Ok(())).is_err());
    let vues = r.traces.etendues.borrow();
    let e = vues
        .as_ref()
        .unwrap()
        .iter()
        .find(|v| v.adresse == l.feuille)
        .unwrap();
    assert_eq!(e.refus, Some(veto));
    assert_eq!(e.unique(0x900), Some(0x1001e));
    assert!(e.mots.iter().all(|(o, _)| !(0x608..0x624).contains(o)));
    heap::M.with_borrow(|m| {
        let lus = &m.space.lectures[debut..];
        assert_eq!(lus.len(), r.traces.retraits.get());
        assert!(lus.iter().all(|&p| l.exclure(p, 4096).is_ok()));
        assert!(m.space.presente.is_none());
    });
    // Export optique du rejeu sur demande. Les données DRHD, portées,
    // fins de chaîne et témoins de cartes sont des stimuli de laboratoire.
    if let Some(sortie) = std::env::var_os("NOVA_ANNEXE_PEG") {
        let mut octets = b"NVPCID01\x10\0\0\0\0\0\0\0".to_vec();
        crate::annexe_optique::ajouter(
            &mut octets,
            r.traces.retraits.get(),
            false,
            veto,
            "",
            |a| {
                let mut c = crate::annexe_optique::Cartes::default();
                c.ligne(1, 0, [0xfed10000, 32768, 0, 0])?;
                for f in obs.fonctions {
                    let id = (f.segment, f.bus, f.devfn);
                    let t = vues
                        .as_ref()
                        .unwrap()
                        .iter()
                        .find(|t| t.adresse == id)
                        .unwrap();
                    a.fonction(id, f.ident, f.classe, Some((t.refus, &t.mots)))?;
                }
                for (p, v) in &observations {
                    let (_, x) = v.as_ref().unwrap();
                    a.unite(0, *p, Ok((x.version, x.cap, x.ecap, x.gsts, x.fsts)))?;
                    c.ligne(2, 0, [*p, 4096, 0, 0])?;
                    for f in obs.fonctions {
                        if (f.bus == 0 && f.devfn == 16) == (*p == 0xfed90000) {
                            c.ligne(8, u32::from(u16::from_be_bytes([f.bus, f.devfn])), [0; 4])?;
                        }
                    }
                }
                a.cartes(&c)?;
                a.origine(None, veto)?;
                a.lecture_cpu()
            },
        )
        .unwrap();
        std::fs::write(sortie, octets).unwrap();
    }
    println!(
        "PEG simulation | 5696/97 + fin 900 simulee | 2 lectures CPU | veto VSEC DMA IRQ USB conserve"
    );
    // Chaque faute est indépendante. Même après réparation, l'incarnation
    // qui a vu une erreur reste refusée. Aucune lecture de DRHD en échec.
    for (p, v) in [
        (port + 60, 8 << 16),
        (port + 60, 4 << 16),
        (port + 60, 64 << 16),
        (port + 4, 0x100005),
        (port + 32, 0xfed0de00),
        (port + 44, 1),
        (port + 24, 0x020100),
        (port + 160, 0x01620010),
        (port + 200, 32),
        (port + 256, 0x1000b),
        (gpu + 16, 0xfed90000),
        (gpu + 0x604, 0xfff10001),
        (gpu + 0x600, 0x6101000b),
        (gpu + 0x900, 0x6001001e),
        (gpu + 0x900, 0x6101001e),
        (gpu + 0x900, 0x10023),
        (gpu + 0x900, 0x10035),
        (gpu + 0x900, 0),
        (gpu + 0x900, u32::MAX),
    ] {
        let old = heap::M.with_borrow(|m| {
            (m.space.pages[&(p & !4095)][((p & 4095) / 8) as usize] >> ((p & 4) * 8)) as u32
        });
        ecrire(p, v);
        let t = mmio::Observation {
            traces: &mmio::Traces::default(),
            ..*obs
        };
        let i = captures();
        assert!(lot(&t).iter().all(|x| x.1.is_err()), "faute {p:x} {v:x}");
        assert!(t.traces.veto_materiel().is_some());
        ecrire(p, old);
        assert!(lot(&t).iter().all(|x| x.1.is_err()));
        heap::M.with_borrow(|m| assert!(!m.space.lectures[i..].iter().any(|p| pages.contains(p))));
    }
    // Une portée non prouvée reste locale. La première unité doit être
    // refusée sans la toucher, même avec une frontière mémoire valide.
    let t = mmio::Observation {
        traces: &mmio::Traces::default(),
        ..*obs
    };
    let i = captures();
    let mut candidats = pages.map(|p| (p, Err("absent")));
    t.lot_drhd(Some(h), t.decodeurs_vtd(h), &mut candidats, |p| {
        if p == pages[0] {
            Err("portee manquante simulee")
        } else {
            role(p)
        }
    });
    assert!(candidats[0].1.is_err() && candidats[1].1.is_ok());
    heap::M.with_borrow(|m| assert!(!m.space.lectures[i..].contains(&pages[0])));

    // Changer le fournisseur de la feuille ne doit rien autoriser de plus.
    // Instrumenter chaque lecture, y compris lors d'un changement de lien.
    let mut autre = fonction(0, 0xabcd1234, 0x03020001);
    autre.bus = 1;
    for instable in [false, true] {
        use std::cell::Cell;
        let n = Cell::new(0);
        let lire = |o: usize| {
            assert!(
                !(0x608..0x624).contains(&o) && o != 0x980,
                "corps ou lien substitue lu"
            );
            if o == 0 {
                return autre.ident;
            }
            if o == 8 {
                return autre.classe;
            }
            if o == 0x600 {
                n.set(n.get() + 1);
                if instable && n.get() >= 3 {
                    return 0x9801000b;
                }
            }
            e.unique(o as u16)
                .unwrap_or_else(|| panic!("offset inattendu {o:x}"))
        };
        let v = rapport::natives::observer_cpu(
            lire,
            |_, _| {},
            Some(Some(&autre)),
            &Cell::new(None),
            Some((l.feuille, obs.natif.unwrap())),
            &Cell::new(None),
            &Cell::new(None),
            &Cell::new(None),
            Some(l),
        );
        if instable {
            assert!(v.is_err());
        } else {
            assert!(v.unwrap().unwrap().opaque.is_some());
        }
    }
    println!(
        "PEG simulation | portee absente sans lecture | autre fabricant | lien substitue interdit"
    );
    // Interdire aussi la première observation en cas de dérive à la
    // seconde lecture du lot. Le statut IRQ/DMA ne peut en bénéficier.
    let t = mmio::Observation {
        traces: &mmio::Traces::default(),
        ..*obs
    };
    let i = captures();
    heap::M
        .with_borrow_mut(|m| m.space.mutation = Some((pages[1], port + 56, 0x001801ff_00000000)));
    assert!(lot(&t).iter().all(|x| x.1.is_err()));
    assert!(!t.traces.lecture_seule());
    heap::M.with_borrow_mut(|m| {
        assert!(m.space.mutation.is_none());
        assert_eq!(
            m.space.lectures[i..]
                .iter()
                .filter(|p| pages.contains(p))
                .count(),
            2
        );
        assert!(m.space.presente.is_none());
        for (p, v) in [port, gpu].into_iter().zip(ancien) {
            *m.space.pages.get_mut(&p).unwrap().as_mut() = v;
        }
    });
    println!("PEG simulation | rejets de route, chaine, fenetres et derive tardive | lot invalide");
}
