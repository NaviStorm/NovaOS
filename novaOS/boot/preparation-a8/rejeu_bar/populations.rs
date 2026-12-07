// SPDX-License-Identifier: MIT
//! Rejouer les populations entières sur la même Observation que le noyau.
//! Les fichiers .pci, bbc3949a.txt et les champs explicitement marqués sont observés. Les autres complétions
//! sont des stimuli de laboratoire, même si elles coïncident avec Windows.
use super::*;
#[path="lecture_cpu.rs"]
mod lecture_cpu;
#[path="fixture_r05.rs"]
mod fixture_r05;
type Id = (u8, u8);
fn x(s: &str) -> u64 {
    u64::from_str_radix(s, 16).unwrap()
}
fn id(s: &str) -> Id {
    assert_eq!(&s[..5], "0000:");
    (x(&s[5..7]) as u8, (8 * x(&s[8..10]) + x(&s[11..])) as u8)
}
#[derive(Default)]
struct Entete {
    mots: [u32; 16],
    connus: usize,                        // longueur exacte du préfixe QR
    tailles: BTreeMap<usize, (u64, u64)>, // ordinal EFI, et non numéro du DWORD
}
impl Entete {
    fn simulation(&mut self, i: usize, v: u32) {
        assert!(i >= self.connus, "écrasement d'un mot QR");
        self.mots[i] = v;
    }
    fn ajouter(&mut self, ordinal: usize, slot: usize, base: u64, n: u64, large: bool) {
        self.simulation(4 + slot, base as u32 | if large { 4 } else { 0 });
        if large {
            self.simulation(5 + slot, (base >> 32) as u32);
        }
        assert!(self.tailles.insert(ordinal, (base, n)).is_none());
    }
}
fn completer(tiger: bool, f: &mut BTreeMap<Id, Entete>) {
    // Pont, fonctions finales et tailles non photographiées. Aucun de ces
    // choix n'est lié au pilote ni consulté dans le diagnostic livré.
    if tiger {
        let son = f.get_mut(&(0, 251)).unwrap();
        son.ajouter(0, 0, 0x603d160000, 16384, true);
        son.ajouter(3, 4, 0x603d000000, 1 << 20, true);
        let sm = f.get_mut(&(0, 252)).unwrap();
        sm.ajouter(0, 0, 0x603d16c000, 256, true);
        sm.simulation(8, 0xefa1);
        // Deux mots SPI issus du relevé physique antérieur, reste synthétique.
        let spi = f.get_mut(&(0, 253)).unwrap();
        spi.simulation(1, 0x402);
        spi.ajouter(0, 0, 0xfe010000, 4096, false);
        f.get_mut(&(0, 254))
            .unwrap()
            .ajouter(0, 0, 0x84400000, 0x20000, false);
    } else {
        let p = f.get_mut(&(0, 227)).unwrap();
        p.simulation(6, 0x030300);
        p.simulation(8, 0xdf10df10);
        p.simulation(9, 0x1fff1);
        p.simulation(13, 0x40);
        f.get_mut(&(0, 248)).unwrap().simulation(3, 0x800000);
        let son = f.get_mut(&(0, 251)).unwrap();
        son.ajouter(0, 0, 0xdf324000, 16384, true);
        son.ajouter(3, 4, 0xdf300000, 65536, true);
        let sm = f.get_mut(&(0, 252)).unwrap();
        sm.ajouter(0, 0, 0xdf32a000, 256, true);
        sm.simulation(8, 0xf041);
        let eth = f.get_mut(&(3, 0)).unwrap();
        eth.ajouter(0, 0, 0xdf100000, 256 << 10, true);
        eth.simulation(6, 0xd001);
    }
}

#[test]
fn populations_entieres() {
    let _g = SERIE.lock().unwrap();
    for (tiger, texte) in [
        (false, include_str!("msi.pci")),
        (true, include_str!("dynabook.pci")),
    ] {
        let mut f = BTreeMap::<Id, Entete>::new();
        let mut routes = vec![];
        let mut titres = vec![];
        let mut roles = vec![];
        let mut u = CouvertureDeclaree {
            unites: vec![],
            reservations: vec![],
        };
        let (mut ecam, mut dernier) = (0, 0);
        let mut windows = 0;
        for ligne in texte.lines() {
            let v = ligne.split_whitespace().collect::<Vec<_>>();
            match v[0] {
                "#" => (),
                "mcfg" => {
                    ecam = x(v[1]);
                    dernier = x(v[2]) as u8;
                }
                "rmrr" => u.reservations.push((
                    0,
                    Reservation {
                        debut: x(v[1]),
                        octets: x(v[2]),
                    },
                )),
                "defaut" | "direct" => {
                    u.unites.push(x(v[1]));
                    let d =
                        (v[0] == "direct").then(|| (x(v[2]) as u8, x(v[3]) as u8, x(v[4]) as u8));
                    roles.push(rapport::decodeurs::portee(d.is_none(), d));
                }
                "pci" => {
                    let mut e = Entete::default();
                    e.mots[0] = x(v[2]) as u32;
                    e.mots[2] = x(v[3]) as u32;
                    assert!(f.insert(id(v[1]), e).is_none());
                }
                "qr" => {
                    let e = f.get_mut(&id(v[1])).unwrap();
                    assert_eq!(e.connus, 0);
                    assert_eq!((e.mots[0], e.mots[2]), (x(v[2]) as u32, x(v[4]) as u32));
                    for (i, m) in v[2..].iter().enumerate() {
                        e.mots[i] = x(m) as u32;
                        e.connus += 1;
                    }
                }
                "racine" => routes.push((x(v[1]), x(v[2]))),
                "efi" => assert!(
                    f.get_mut(&id(v[1]))
                        .unwrap()
                        .tailles
                        .insert(x(v[2]) as usize, (x(v[3]), x(v[4])))
                        .is_none()
                ),
                "windows-Port" | "windows-Memoire" => {
                    assert!(f.contains_key(&id(v[1])) && x(v[3]) > 0);
                    windows += 1;
                }
                _ => panic!("ligne inconnue"),
            }
        }
        let complets = f.values().filter(|e| e.connus == 16).count();
        let bornes: usize = f.values().map(|e| e.tailles.len()).sum();
        assert_eq!(
            (f.len(), complets, bornes, dernier),
            if tiger {
                (21, 16, 14, 88)
            } else {
                (16, 10, 12, 255)
            }
        );
        completer(tiger, &mut f);
        let mut b = Bus {
            ecam,
            ..Default::default()
        };
        let mut fs = vec![];
        let mut fixes = vec![];
        for (a, e) in &f {
            let (bus, d) = *a;
            let p = ecam + (u64::from(bus) << 20) + (u64::from(d) << 12);
            let m = e.mots;
            for i in (0..16).step_by(2) {
                b.mot(
                    p + 4 * i as u64,
                    u64::from(m[i]) | (u64::from(m[i + 1]) << 32),
                );
            }
            let mut h = fonction(d, m[0], m[2]);
            h.bus = bus;
            let pont = (m[3] >> 16) & 127 == 1;
            if pont {
                let [parent, s, fin, _] = m[6].to_le_bytes();
                assert_eq!(parent, bus);
                h.pont = Some((s, fin));
                b.secondaires.push(s);
                for i in 8..10 {
                    let mut lo = u64::from(m[i] & 0xfff0) << 16;
                    let mut hi = u64::from(m[i] & 0xfff00000) | 0xfffff;
                    if m[i] & 1 != 0 {
                        lo |= u64::from(m[10]) << 32;
                        hi |= u64::from(m[11]) << 32;
                    }
                    if lo <= hi {
                        titres.push((lo, hi + 1 - lo, [0, 0, bus, d, 4, 4, (4 * i) as u8, 0]));
                    }
                }
            }
            if m[1] & (1 << 20) != 0 {
                // Les corps des capacités manquent. Exercer une chaîne
                // descendante synthétique sur les ponts et un lien terminal ailleurs.
                let pos = p + u64::from(m[13] & 255);
                assert!(pos >= p + 64 && pos % 8 == 0);
                if pont {
                    b.mot(pos, 0x420010);
                    b.mot(p + 256, 0x28010001);
                    b.mot(p + 0x280, 0x1801000d);
                    b.mot(p + 0x180, 0x1000f);
                } else if tiger && (bus,d)==(0,16) {
                    assert_eq!(m[0],0x9a498086);
                    // +320 relevé sur dce5dc0e. Le relevé 37432fca ajoute
                    // contrôle, état, effectifs et Device ID VF. Le lien de
                    // dépendance, offset, pas, pages et VF BAR restent simulés.
                    b.mot(pos,0x20010);
                    b.mot(p+256,0x32010001);
                    b.mot(p+0x320,0x00010010);
                    b.mot(p+0x328,0x0007_0007_0000_0000);
                    b.mot(p+0x330,0x0001_0020_0000_0000);
                    b.mot(p+0x338,0x0000_0001_9a49_0000);
                    b.mot(p+0x340,1);
                } else if tiger && (bus,d)==(0,20*8+3) {
                    assert_eq!(m[0],0xa0f08086);
                    // Chaîne synthétique. Les cinq mots +164..174 et
                    // BAR0 sont maintenant observés sur 9ea4c34f.
                    b.mot(pos,0x20010);
                    b.mot(p+0x100,0x14010001);
                    b.mot(p+0x140,0x14c10003);
                    b.mot(p+0x148,0x15410018_00000000);
                    b.mot(p+0x150,0x1641001e_00000000);
                    b.mot(p+0x160,0x0001000b_00000000);
                    b.mot(p+0x168,0x00000000_01400010);
                    b.mot(p+0x170,0x00000800_31800001);
                } else {
                    b.mot(pos, 1);
                }
            }
            let mut slot = 0;
            let mut k = 0;
            let mut n = 0;
            while slot < if pont { 2 } else { 6 } {
                let lo = m[4 + slot];
                let large = lo & 7 == 4;
                if lo != 0 && lo & 1 == 0 {
                    let base = u64::from(lo & !15)
                        | if large {
                            u64::from(m[5 + slot]) << 32
                        } else {
                            0
                        };
                    let (attendue, len) = e.tailles[&k];
                    assert_eq!(base, attendue);
                    if tiger && *a == (0, 253) {
                        fixes.resize(24, 0);
                        fixes[..8].copy_from_slice(&base.to_le_bytes());
                        fixes[8..12].copy_from_slice(&lo.to_le_bytes());
                        fixes[12..14].copy_from_slice(&(m[1] as u16).to_le_bytes());
                        fixes[17] = d;
                        titres.insert(0, (base, len, [0, 0, bus, d, 5, 6, 16, 0]));
                    } else {
                        assert_eq!(
                            routes
                                .iter()
                                .filter(|&&(r, t)| r <= base && base + len <= r + t)
                                .count(),
                            1
                        );
                        titres.push((base, len, [0, 0, bus, d, 1, 1, 16 + 4 * slot as u8, 0]));
                    }
                    n += 1;
                }
                slot += if large { 2 } else { 1 };
                k += 1;
            }
            assert_eq!(n, e.tailles.len());
            fs.push(h);
        }
        // Superposer le dernier relevé sans altérer les projections Windows/QR.
        // Le corps VC, les autres liens et les valeurs PM restent synthétiques.
        let precedent=include_str!("bbc3949a.txt");
        let mut ajouts=0;
        for ligne in precedent.lines().filter(|l|!l.starts_with('#')) {
            let mots:Vec<_>=ligne.split_whitespace().collect();
            let a=id(mots[1]);
            if (mots[1]=="0000:00:01.0")==tiger {continue}
            let m=f[&a].mots;
            let p=ecam+(u64::from(a.0)<<20)+(u64::from(a.1)<<12);
            ajouts+=1;
            if mots[0]=="exclusion" {
                assert!(tiger && x(mots[2])==u64::from(m[0]));
                assert_eq!(f[&a].tailles[&0],(x(mots[6]),x(mots[7])));
                b.mot(p,(u64::from(m[1]&0xffff0000)|x(mots[3]))<<32|x(mots[2]));
                b.mot(p+16,x(mots[4])|(x(mots[5])<<32));
                b.mot(p+0x80,0x39001);
                b.mot(p+0x90,0xf0140009);
                b.mot(p+0x98,0x24c1_00002101);
            } else {
                assert_eq!(mots[0],"vc");
                let o=x(mots[2]);
                let h=x(mots[3]);
                if tiger {
                    assert_eq!(m[2]>>8,0x010802);
                    b.mot(p+u64::from(m[13]&255),0x20010);
                    b.mot(p+0x100,0x15020001);
                    b.mot(p+0x260,0x1001e);
                } else {
                    assert_eq!(m[0],0x19018086);
                    // Lien mémoire négatif simulé vers le voisin DMI.
                    b.mot(p+0x140,0x100_28010005);
                    b.mot(p+0x150,1);
                    b.mot(p+0x158,0xfed18000);
                }
                b.mot(p+o,h);
                b.mot(p+o+8,0);
                b.mot(p+o+16,0x800000ff_00000000);
                b.mot(p+o+24,0);
            }
        }
        assert_eq!(ajouts,if tiger {3} else {1});
        for (r, n) in routes {
            titres.push((r, n, [0,0,0,0,0,4,0,0]));
        }
        // Relevés du pont. TOLUD, registres MCH, réponses VT-d et cartes
        // mémoire sont des hypothèses positives explicites du banc.
        let (mch, cap, ep, dmi) = if tiger {
            (0xfedc0001, 0xf2006410u64, 0xfeda1001, 0xfeda0001)
        } else {
            (0xfed10001, 0x62012671, 0xfed19001, 0xfed18001)
        };
        for (o, v) in [
            (0x40, ep),
            (0x48, mch),
            (0x60, ecam | 1),
            (0x68, dmi),
            (
                0xb8,
                if tiger {
                    0x6900000100000000
                } else {
                    0x8000000100000000
                },
            ),
        ] {
            b.mot(ecam + o, v);
        }
        b.mot(ecam + 0xe0, (cap << 32) | 1);
        for (&p, role) in u.unites.iter().zip(&roles) {
            let o = match role {
                Portee::Defaut => 0x5410,
                Portee::Graphique => 0x5400,
                Portee::Thunderbolt(i) => 0x7888 + 8 * u64::from(*i),
                _ => panic!(),
            };
            b.mot(mch - 1 + o, p | 1);
            b.mot(p, 0x10);
            b.mot(p + 8, 0x1234);
            b.mot(p + 16, 10);
            b.mot(p + 32, 0xdead0000);
        }
        heap::M.with_borrow_mut(|m| m.space = b);
        let mut origines = vec![];
        let mut pci = vec![];
        for (base, len, champ) in &titres {
            origines.extend(base.to_le_bytes());
            origines.extend(base.to_le_bytes());
            origines.extend(len.to_le_bytes());
            origines.extend(champ);
            pci.extend(base.to_le_bytes());
            pci.extend(len.to_le_bytes());
        }
        let registre = Registre::lire(&origines, &pci, &fixes, &fs).unwrap();
        let mcfg = [hardware::acpi::Ecam {
            base: ecam,
            segment: 0,
            first_bus: 0,
            last_bus: dernier,
        }];
        let taille = 256u64 << 20;
        let plage = [ecam.to_le_bytes(), taille.to_le_bytes()].concat();
        let mut carte = [0u8; 40];
        carte[0] = 11;
        carte[8..16].copy_from_slice(&ecam.to_le_bytes());
        carte[24..32].copy_from_slice(&(taille >> 12).to_le_bytes());
        carte[32] = 1;
        carte[39] = 128;
        let mut pi = [0u8; 40];
        pi[..16].copy_from_slice(&plage);
        pi[16..24].copy_from_slice(&0xc300000000026001u64.to_le_bytes());
        pi[24..32].copy_from_slice(&0x8000000000000001u64.to_le_bytes());
        pi[32] = 3;
        pi[36] = 17;
        let ressources = Ressources {
            pci: &pci,
            fixes: &pci[..if tiger { 16 } else { 0 }],
            plateforme: &[],
            pont: Some((ecam | 1, mch)),
            ecam_reserve: false,
            pi_complet: tiger,
            faits_pi: Some(if tiger { &pi } else { &[] }),
            interdits: if tiger { &plage } else { &[] },
        };
        ressources.verifier_faits().unwrap();
        let obs = mmio::Observation {
            traces: &mmio::Traces::default(),
            carte: &carte,
            pas: 40,
            unites: &u,
            ecam: &mcfg,
            ressources: Some(ressources),
            exclusions: &[],
            pairs: None,
            natif: Some(registre),
            fonctions: &fs,
        };
        let h = obs.pont(&fs).unwrap();
        let bilan = obs.recenser(&h).unwrap_or_else(|e| {
            panic!("{e} {:?} {:?}", obs.traces.pci.get(), obs.traces.bar.get())
        });
        assert_eq!(bilan.fonctions, f.len());
        assert!(bilan.retour.is_some());
        let d = obs.decodeurs_vtd(&h).unwrap();
        for (&p, &role) in u
            .unites
            .iter()
            .zip(&roles)
            .filter(|(_, r)| **r == Portee::Defaut)
            .chain(
                u.unites
                    .iter()
                    .zip(&roles)
                    .filter(|(_, r)| **r != Portee::Defaut),
            )
        {
            let (_, v) = obs.drhd(p, Some(&h), d, role).unwrap();
            assert_eq!(
                (v.version, v.cap, v.ecap, v.gsts, v.fsts),
                (16, 0x1234, 10, 0, 0)
            );
            assert_eq!(
                (v.racine, v.file, v.interruptions),
                (true, Some(false), Some(false))
            );
            println!("simulation DRHD {p:x} {role:?} VER=10 CAP=1234 ECAP=a GSTS=0 FSTS=0");
        }
        heap::M.with_borrow(|m|{
            let pages=&m.space.lectures;
            assert_eq!(pages.len(),obs.traces.retraits.get());
            assert!(!obs.traces.doute.get() && m.space.presente.is_none());
            for interdit in [ecam+4096,0xfe010000,0xdead0000]{assert!(!pages.contains(&interdit));}
            assert!(pages.iter().all(|&p|!(ecam..ecam+taille).contains(&p) || p<ecam+((u64::from(dernier)+1)<<20)));
            assert_eq!(pages.iter().find(|p|u.unites.contains(p)),Some(&0xfed91000));
            println!("simulation fonctions={} QR_complets={complets} tailles_EFI={bornes} ressources_Windows_separees={windows} exclusions={} retraits={} SPI=0 pointeurs_suivis=0",f.len(),titres.len(),pages.len());
        });
        assert_eq!(obs.traces.vf.borrow().as_ref().unwrap().len(),usize::from(tiger));
        if tiger {
            let p=ecam+(16<<12);
            let muter=|mot:u64|heap::M.with_borrow_mut(|m|m.space.mot(p+0x330,mot));
            let activer=|ctrl:u64|heap::M.with_borrow_mut(|m|m.space.mot(p+0x328,0x0007_0007_0000_0000|ctrl));
            let r=mmio::Observation{traces:&mmio::Traces::default(),..obs};
            r.recenser(&h).unwrap();
            muter(0x0001_0020_0000_0002);
            assert_eq!(r.recenser(&h).unwrap_err(),"SR-IOV modifie entre inventaires");
            activer(9);
            let r=mmio::Observation{traces:&mmio::Traces::default(),..obs};
            assert_eq!(r.recenser(&h).unwrap_err(),"VF actives | plage non bornee");
            let (a,v)=r.traces.vf_refus.get().unwrap();
            assert_eq!((a,v.pos,v.mots[0],v.rid),((0,0,16),0x320,0x10010,Some((48,49))));
            activer(0);
            muter(0x0001_0020_0000_0000);
            assert!(r.decodeurs_vtd(&h).is_err());
            heap::M.with_borrow(|m|assert!(m.space.presente.is_none()));
            let vf=obs.traces.vf.borrow().as_ref().unwrap()[0].1;
            assert_eq!((vf.mots[2],vf.mots[3],vf.mots[4] as u16,vf.mots[6]>>16),(0,0x70007,0,0x9a49));
            println!("SR-IOV observe +320=00010010 controle=0 etat=0 7/7/0 DID=9a49 | complement simule");
            let (a,v)=obs.traces.profils.borrow().as_ref().unwrap()[0];
            assert_eq!(a,(0,0,163));
            assert_eq!((v.pos,v.entete,v.definition),(0x164,0x1000b,Some(0x01400010)));
            assert_eq!(v.dev_idle,Some([0,0x31800001,0x800]));
            assert_eq!(v.bar,Some((0x603d164000,0x603d164000,0x4000)));
            let wifi=ecam+(163<<12);
            let changer=|pos:u64,x:u64|heap::M.with_borrow_mut(|m|m.space.mot(wifi+pos,x));
            // Deux observations individuellement admissibles, mais
            // incohérentes entre inventaires. Même une disparition bloque.
            for (pos,avant,apres) in [(0x170,0x800_31800001,0x801_31800001),
                                      (0x150,0x1641001e_00000000,0x0001001e_00000000)] {
                let r=mmio::Observation{traces:&mmio::Traces::default(),..obs};
                r.recenser(&h).unwrap();
                changer(pos,apres);
                assert_eq!(r.recenser(&h).unwrap_err(),"VSEC modifiee entre inventaires");
                changer(pos,avant);
                assert!(r.decodeurs_vtd(&h).is_err());
            }
            heap::M.with_borrow(|m| {
                assert!(m.space.presente.is_none());
                assert!(m.space.lectures.iter().all(|x|!(0x603d164000..0x603d168000).contains(x)));
            });
            println!("VSEC observee +164=0001000b +168=01400010 +16c=0 +170=31800001 +174=800 | BAR0 exclu | mutation et disparition refusees");
            let vues=obs.traces.barres.borrow();
            let vue=|d|vues.as_ref().unwrap().iter().find(|v|v.adresse==(0,0,d)).copied().unwrap();
            assert_eq!(vue(253).etats[0],rapport::natives::bar::Etat::Fixe);
            assert_eq!(vue(168).exclusion,Some((0x603d16f000,4096)));
            assert_eq!(vue(168).commande,4);
            assert_eq!(vue(170).exclusion,Some((0x603d16e000,4096)));
            assert_eq!(vue(170).commande,4);
            assert!(registre.exclure(0x603d16e000,4096).is_err());
            assert!(registre.exclure(0x603d16f000,4096).is_err());
            heap::M.with_borrow(|m|assert!(m.space.lectures.iter().all(|&p|
                p!=0 && !(0x603d16e000..0x603d170000).contains(&p))));
            let m=|d:u64,o:u64,x:u64|heap::M.with_borrow_mut(|m|m.space.mot(ecam+(d<<12)+o,x));
            for (o,x,initial) in [(0,0x00100000_a0e88086,0x00100004_a0e88086),
                                    (16,0x603d16f004,4),(0x98,0x24c0_00002101,0x24c1_00002101)] {
                let r=mmio::Observation{traces:&mmio::Traces::default(),..obs};
                r.recenser(&h).unwrap();
                m(168,o,x);
                assert_eq!(r.recenser(&h).unwrap_err(),"BAR ou commande modifies entre inventaires");
                m(168,o,initial);
                assert!(r.decodeurs_vtd(&h).is_err());
            }
            println!("I2C observes 00:15.0 et 00:15.2 CMD=0004 BAR0=4/0 | exclusions EFI 603d16f000 et 603d16e000 | changements bloques");
        }
        let (a,p,o,entete)=if tiger {((0,88,0),ecam+(88<<20),0x150,0x26010002)}
            else {((0,0,8),ecam+(8<<12),0x100,0x14010002)};
        {
            let e=obs.traces.etendues.borrow();
            let t=e.as_ref().unwrap().iter().find(|t|t.adresse==a).unwrap();
            let vc=t.canaux[0].unwrap();
            assert_eq!((vc.pos as u64,vc.entete,vc.actifs),(o,entete,1));
            println!("VC observe +{o:03x}={entete:08x} | corps et suite simules | inventaire complet");
        }
        let modifier=|o:u64,x:u64|heap::M.with_borrow_mut(|m|m.space.mot(p+o,x));
        // Un autre état admissible en soi invalide l'incarnation initiale.
        let r=mmio::Observation{traces:&mmio::Traces::default(),..obs};
        r.recenser(&h).unwrap();
        modifier(o+16,0x80000001_00000000);
        assert_eq!(r.decodeurs_vtd(&h).err().unwrap(),"chaine, registres ou table PCIe modifies entre inventaires");
        modifier(o+16,0x800000ff_00000000);
        assert!(r.recenser(&h).is_err());
        if !tiger {
            for cible in [mch&!1,0xfed91000,ecam] {
                let r=mmio::Observation{traces:&mmio::Traces::default(),..obs};
                modifier(0x158,cible);
                let debut=heap::M.with_borrow(|m|m.space.lectures.len());
                if cible==0xfed91000 {
                    let decodeurs=r.decodeurs_vtd(&h).unwrap();
                    assert!(matches!(r.drhd(cible,Some(&h),decodeurs,Portee::Defaut),
                                     Err("collision avec une page RCRB declaree")));
                } else {assert!(r.decodeurs_vtd(&h).is_err());}
                if cible!=ecam {heap::M.with_borrow(|m|assert!(!m.space.lectures[debut..].contains(&cible)));}
            }
            modifier(0x158,0xfed18000);
        }
        // Perdre chaque titre à tour de rôle. La correction de la preuve
        // en cours de démarrage ne doit jamais blanchir le premier refus.
        for (base, _, champ) in &titres {
            if champ[4] == 0 {
                continue;
            }
            let p = ecam + (u64::from(champ[2]) << 20) + (u64::from(champ[3]) << 12);
            let pos = usize::from(champ[6]) / 8;
            let shift = (champ[6] & 4) * 8;
            let modifier = || {
                heap::M.with_borrow_mut(|m| {
                    m.space.pages.get_mut(&p).unwrap()[pos] ^= 0x100000u64 << shift
                })
            };
            let r = mmio::Observation {
                traces: &mmio::Traces::default(),
                ..obs
            };
            modifier();
            let err = r.recenser(&h).unwrap_err();
            modifier();
            assert_eq!(r.traces.bar.get().unwrap().efi.unwrap().0, *base);
            assert_eq!(r.recenser(&h).unwrap_err(), err);
            assert!(r.decodeurs_vtd(&h).is_err());
            heap::M.with_borrow(|m| assert!(m.space.presente.is_none()));
        }

        // Second passage distinct. Le positif historique à six unités
        // ci-dessus omet le blocage NVIDIA. Ne jamais le présenter comme
        // la projection des dernières photos. Seuls deux DWORD par machine
        // viennent de fab25cc7. Les liens entrants et Flags sont simulés.
        let ligne=include_str!("fab25cc7.txt").lines()
            .filter(|l|!l.starts_with('#')).nth(usize::from(tiger)).unwrap();
        let colonnes:Vec<_>=ligne.split_whitespace().collect();
        let (bus,devfn)=id(colonnes[1]);
        let p=ecam+(u64::from(bus)<<20)+(u64::from(devfn)<<12);
        let pos=x(colonnes[2]);
        let mots=x(colonnes[3])|(x(colonnes[4])<<32);
        let pf=fs.iter().find(|f| (f.bus,f.devfn)==(bus,devfn)).unwrap();
        let debut=heap::M.with_borrow_mut(|m|{
            m.space.mot(p+if tiger {64} else {96},if tiger {0x420010} else {0x20010});
            m.space.mot(p+256,(pos<<20)|0x10003);
            m.space.mot(p+pos,mots);
            if tiger {
                // Même passage, deuxième port de fa8940c9. Seuls les Flags,
                // l'identité et les deux DWORD DPC sont observés ici.
                let p2 = p + 4096;
                assert!(fs.iter().any(|f| (f.bus,f.devfn,f.ident)==(0,57,0x9a258086)));
                m.space.mot(p2+64,0x01420010);
                m.space.mot(p2+256,0xa0010003);
                m.space.mot(p2+0xa00,0x00000020_0001001d);
            }
            m.space.lectures.len()
        });
        let r=mmio::Observation{traces:&mmio::Traces::default(),..obs};
        if tiger {
            assert_eq!(pf.ident,0x9a238086);
            assert_eq!(r.recenser(&h).unwrap().fonctions,21);
            r.decrire_pcie(&h,pf).unwrap();
            let d=r.decodeurs_vtd(&h).unwrap();
            for (&page,&role) in u.unites.iter().zip(&roles).filter(|(_,v)|**v==Portee::Defaut)
                .chain(u.unites.iter().zip(&roles).filter(|(_,v)|**v!=Portee::Defaut)) {
                let (_,v)=r.drhd(page,Some(&h),d,role).unwrap();
                assert_eq!((v.version,v.cap,v.ecap,v.gsts,v.fsts),(16,0x1234,10,0,0));
            }
            // IMG_5719 et IMG_5720, mêmes cinq registres par unité. Les
            // autres données viennent du banc, y compris RTADDR sentinelle.
            let mesures = [
                (0xfed91000, 0x10, 0x00d2008c40660462, 0xf050da),
                (0xfed90000, 0x40, 0x01c0000c40660462, 0x29a00f0505e),
                (0xfed84000, 0x10, 0x00d2008c40660462, 0xf050da),
                (0xfed85000, 0x10, 0x00d2008c40660462, 0xf050da),
            ];
            heap::M.with_borrow_mut(|m| {
                for (p, ver, cap, ecap) in mesures {
                    m.space.mot(p, u64::from(ver));
                    m.space.mot(p + 8, cap);
                    m.space.mot(p + 16, ecap);
                    m.space.mot(p + 24, 0x40000000 << 32);
                }
            });
            let mut lot = mesures.map(|(p, ..)| (p, Err("non lu")));
            r.lot_drhd(Some(&h), Ok(d), &mut lot, |p| {
                Ok(roles[u.unites.iter().position(|&a| a == p).unwrap()])
            });
            for ((p, lecture), (base, ver, cap, ecap)) in lot.into_iter().zip(mesures) {
                let (_, v) = lecture.unwrap();
                assert_eq!((p, v.version, v.cap, v.ecap, v.gsts, v.fsts),
                           (base, ver, cap, ecap, 0x40000000, 0));
                assert_eq!((v.racine, v.file, v.interruptions), (true, Some(false), Some(false)));
                println!("Rejeu IMG_5719/5720 DRHD {p:x} VER={ver:02x} CAP={cap:x} ECAP={ecap:x}");
            }
            assert!(!r.traces.doute.get());
            heap::M.with_borrow(|m| assert!(!m.space.lectures.contains(&0xdead0000)));
            let vues=r.traces.etendues.borrow();
            let e=vues.as_ref().unwrap().iter().find(|e|e.adresse==(0,bus,devfn)).unwrap();
            let d=e.dpc.unwrap();
            assert!(d.opaque && d.annonce()==0 && d.fin==Some(4096));
            assert!(e.mots.iter().all(|&(o,_)|o<0xa08));
            heap::M.with_borrow(|m|assert_eq!(m.space.lectures[debut..].iter()
                .find(|p|u.unites.contains(p)),Some(&0xfed91000)));
            let second=vues.as_ref().unwrap().iter().find(|e|e.adresse==(0,0,57)).unwrap();
            let d=second.dpc.unwrap();
            assert!(d.opaque && d.flags==0x142 && d.annonce()==0 && d.fin==Some(4096));
            assert!(second.mots.iter().all(|&(o,_)|o<0xa08));
            drop(vues);
            // Une nouvelle tête ne doit pas envoyer le lecteur descriptif
            // dans le journal. Un changement valide isolément reste un veto.
            heap::M.with_borrow_mut(|m|m.space.mot(p+256,0xa2010003));
            assert!(r.decrire_pcie(&h,pf).is_err());
            heap::M.with_borrow_mut(|m|{
                m.space.mot(p+256,(pos<<20)|0x10003);
                m.space.mot(p+pos,0x420_0001001d);
            });
            assert!(r.recenser(&h).is_err());
            heap::M.with_borrow_mut(|m|m.space.mot(p+pos,mots));
            assert!(r.decodeurs_vtd(&h).is_err());
            // Deux obstacles indépendants. Un refus sur le port Thunderbolt
            // ne doit masquer ni le NVMe ni la carte réseau. En revanche
            // un pont sans preuve ferme sa propre branche.
            let disque=ecam+(88<<20);
            heap::M.with_borrow_mut(|m|{
                m.space.mot(p+pos,0x120_0001001d);
                m.space.mot(disque+0x260,0x1ffff);
            });
            let s=mmio::Observation{traces:&mmio::Traces::default(),..obs};
            assert_eq!(s.recenser(&h).unwrap_err(),"DPC | journal RP non borne");
            assert_eq!(s.traces.arret.get(),None);
            let vues=s.traces.etendues.borrow();
            let liste=vues.as_ref().unwrap();
            assert_eq!(liste.len(),21);
            assert_eq!(liste.iter().filter(|t|t.refus.is_some()).count(),2);
            assert!(liste.iter().any(|t|t.adresse==(0,88,0) && t.refus.is_some()));
            assert!(liste.iter().any(|t|t.adresse==(0,0,254) && t.refus.is_none()));
            assert!(s.decodeurs_vtd(&h).is_err());
            let parent=fs.iter().find(|f|f.pont.is_some_and(|(b,_)|b==88)).unwrap();
            let pp=ecam+(u64::from(parent.devfn)<<12);
            let i=heap::M.with_borrow_mut(|m|{
                m.space.mot(pp+256,0x1ffff);
                m.space.lectures.len()
            });
            let t=mmio::Observation{traces:&mmio::Traces::default(),..obs};
            assert!(t.recenser(&h).is_err());
            let vues=t.traces.etendues.borrow();
            let liste=vues.as_ref().unwrap();
            assert!(liste.iter().any(|e|e.adresse==(0,0,parent.devfn) && e.refus.is_some()));
            assert!(liste.iter().any(|e|e.adresse==(0,87,0)));
            assert!(!liste.iter().any(|e|e.adresse==(0,88,0)));
            heap::M.with_borrow(|m|assert!(!m.space.lectures[i..].contains(&disque)));
            println!("collecte simulee | deux refus sur 21 | pont refuse ferme sa descendance | autre bus conserve");
            println!("fab25cc7 simulation Dynabook DPC brut conserve | VC simule | 21 fonctions | 4 DRHD simulees | changement bloque");
        } else {
            assert_eq!(pf.ident,0x139b10de);
            // Le rejeu historique ne contient aucun en-tête exploitable à
            // +900. La projection ne doit donc toujours lire aucune unité.
            assert_eq!(r.recenser(&h).unwrap_err(),"VSEC | suite non prouvee");
            assert!(r.decrire_pcie(&h,pf).is_err());
            assert!(r.decodeurs_vtd(&h).is_err());
            assert_eq!(r.traces.arret.get(),None);
            let vues=r.traces.etendues.borrow();
            let liste=vues.as_ref().unwrap();
            assert_eq!(liste.len(),16);
            assert!(liste.iter().any(|e|e.adresse==(0,3,0) && e.refus.is_none()));
            let (_,v)=r.traces.profil_refus.get().unwrap();
            assert_eq!((v.entete,v.definition),(0x9001000b,Some(0x02410001)));
            assert!(v.bar.is_none() && v.dev_idle.is_none());
            heap::M.with_borrow(|m|assert!(m.space.lectures[debut..].iter()
                .all(|p|!u.unites.contains(p) && !(0xde000000..0xdf000000).contains(p))));
            let gpu=liste.iter().find(|e|e.adresse==(0,1,0)).unwrap();
            assert_eq!(gpu.mot(0x604),Some(0x02410001));
            assert!(gpu.mots.iter().all(|&(o,_)|o<0x608 || o==0x900));
            lecture_cpu::verifier(&obs,&h,ecam,&roles,&origines);
            // Perte du titre conventionnel au même endroit. Pas de
            // prolongement vers ALX lorsque l'indépendance n'est plus établie.
            let debut=heap::M.with_borrow_mut(|m|{
                let v=m.space.pages[&p][2];
                m.space.mot(p+16,v^0x1000);
                m.space.lectures.len()
            });
            let t=mmio::Observation{traces:&mmio::Traces::default(),..obs};
            assert!(t.recenser(&h).is_err());
            assert!(t.traces.arret.get().is_some());
            assert_eq!(t.traces.interruption.get(),Some((0,1,0)));
            heap::M.with_borrow(|m|assert!(!m.space.lectures[debut..].contains(&(ecam+(3<<20)))));
            println!("collecte simulee | MSI 16 dont ALX apres NVIDIA | titre perdu coupe la collecte");
            println!("fab25cc7 simulation MSI refus NVIDIA | aucune page DRHD ou miroir BAR0");
        }
        assert!(!r.traces.doute.get());
        heap::M.with_borrow(|m|assert!(m.space.presente.is_none()));
    }
}

// Rejeu local strict, sans admission globale. Une valeur observée est
// répétée par le modèle. Toute demande d'un offset absent fait échouer le test.
#[test]
fn mots_fa8940c9() {
    use std::cell::Cell;
    use rapport::natives::observer_dpc;
    let mut compte = [0usize; 4];
    for ligne in include_str!("fa8940c9.pci").lines().filter(|s| !s.starts_with('#')) {
        let mut champs = ligne.split_whitespace();
        let bdf = champs.next().unwrap();
        let (bus, devfn) = id(bdf);
        let titre = champs.next().unwrap();
        let mut mots = BTreeMap::new();
        for s in champs {
            let (o,w) = s.split_once('=').unwrap();
            assert!(mots.insert(x(o) as usize,x(w) as u32).is_none());
        }
        let mut f = fonction(devfn,mots[&0],mots[&8]);
        f.bus = bus;
        if (mots[&12] >> 16) & 127 == 1 {
            let [_,a,b,_] = mots[&24].to_le_bytes();
            f.pont = Some((a,b));
        }
        // Registre minimal pour les seules fonctions qui en ont besoin
        // pendant le décodage local. Aucun titre de DRHD n'est reconstitué.
        let mut t = [0u8;64];
        let mut ex = [0u8;32];
        let origine = if let Some((bar,racine)) = titre.split_once('/') {
            let (base,n)=bar.split_once('+').unwrap();
            let (rb,rn)=racine.split_once('+').unwrap();
            t[..8].copy_from_slice(&x(base).to_le_bytes());
            t[8..16].copy_from_slice(&x(base).to_le_bytes());
            t[16..24].copy_from_slice(&x(n).to_le_bytes());
            t[24..32].copy_from_slice(&[0,0,bus,devfn,1,1,16,0]);
            t[32..40].copy_from_slice(&x(rb).to_le_bytes());
            t[40..48].copy_from_slice(&x(rb).to_le_bytes());
            t[48..56].copy_from_slice(&x(rn).to_le_bytes());
            t[61]=4;
            ex[..8].copy_from_slice(&t[..8]);
            ex[8..16].copy_from_slice(&t[16..24]);
            ex[16..24].copy_from_slice(&t[32..40]);
            ex[24..].copy_from_slice(&t[48..56]);
            Some(((0,bus,devfn),Registre::lire(&t,&ex,&[],core::slice::from_ref(&f)).unwrap()))
        } else {
            assert_eq!(titre,"-");
            None
        };
        let dpc = Cell::new(None);
        let vus = RefCell::new(std::collections::BTreeSet::new());
        let verdict = observer_dpc(|o| {
            vus.borrow_mut().insert(o);
            // Un mot absent doit produire le refus. Ne pas inventer un CTL.
            if o==0x148 && matches!(f.ident,0xa1108086|0xa1138086) {
                assert!(!mots.contains_key(&o));
                return u32::MAX;
            }
            *mots.get(&o).unwrap_or_else(||panic!("{bdf} +{o:x} absent"))
        },|_,_|{},Some(Some(&f)),&Cell::new(None),origine,&Cell::new(None),&Cell::new(None),&dpc);
        compte[0]+=1;
        compte[1]+=mots.len();
        if f.ident==0x139b10de {
            assert_eq!(verdict.unwrap_err(),"VSEC NVIDIA | effets et ressources GM107 non prouves");
            assert!(vus.borrow().iter().all(|&o|o<=0x604));
            compte[2]+=1;
        } else if matches!(f.ident,0xa1108086|0xa1138086) {
            assert_eq!(verdict.unwrap_err(),"ACS Intel | bits inconnus");
            assert!(vus.borrow_mut().remove(&0x148));
        } else {
            assert!(verdict.unwrap_or_else(|e|panic!("{bdf} {e}")).is_some());
        }
        if matches!(f.ident,0x9a238086|0x9a258086) {
            let d=dpc.get().unwrap();
            assert_eq!((d.flags,d.entete,d.brut,d.opaque,d.fin),(0x142,0x1001d,0x20,true,Some(4096)));
            assert!(vus.borrow().iter().all(|&o|o<=0xa04));
            compte[3]+=1;
        }
        assert!(vus.borrow().len()<=mots.len());
    }
    assert_eq!(compte,[37,678,1,2]);
    println!("fa8940c9 | 37 fonctions | 678 mots disponibles | 34 locales | veto GM107 | 2 CTL ACS absents refuses");
}
