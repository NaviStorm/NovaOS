// SPDX-License-Identifier: MIT
//! Même Observation que dans le noyau. Seuls les périphériques, les entrées
//! ACPI et la mémoire de la machine sont synthétiques. Une seule épreuve utilise
//! la fenêtre statique. Les permissions CPU sont vérifiées séparément sous Q35.
#![allow(dead_code)]
extern crate alloc;
extern crate self as novaos_vtd_multi;
use std::cell::RefCell;
use std::collections::BTreeMap;
mod garde_tas;
#[path = "../../kernel/src/hardware/physical_dma/lecture.rs"]
mod lecture;
#[path = "../../kernel/src/memory/mmio_passif.rs"]
mod mmio;
mod rapport;
mod annexe_optique;
use rapport::{Fonction, apertures::Ressources, decodeurs::Portee, natives::Registre};
mod admission_a8 {
    pub(crate) use crate::rapport;
    pub mod registres_usb {
        pub fn verifier_pair(
            _: u8,
            _: Option<&[u32; 14]>,
            _: (u64, u64),
            _: impl Fn(usize) -> u32,
        ) -> Result<(), &'static str> {
            panic!("dépendance au témoin historique")
        }
    }
}
mod hardware {
    pub mod acpi {
        pub struct Ecam {
            pub base: u64,
            pub segment: u16,
            pub first_bus: u8,
            pub last_bus: u8,
        }
    }
    pub mod physical_dma {
        pub(crate) use crate::lecture;
    }
}
struct Reservation {
    debut: u64,
    octets: u64,
}
struct CouvertureDeclaree {
    unites: Vec<u64>,
    reservations: Vec<(u16, Reservation)>,
}
mod smp {
    pub static ONLINE: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(1);
}
const PAGE: u64 = 4096;
const PHYS_MASK: u64 = 0x000f_ffff_ffff_f000;
type Page = [u64; 512];
static SERIE: std::sync::Mutex<()> = std::sync::Mutex::new(());
#[repr(align(4096))]
struct Alignee(Page);
static mut FENETRE: Alignee = Alignee([0;512]);
const SCRATCH: *mut Page = (&raw mut FENETRE).cast();
enum Error {
    Missing,
    Verification,
}
enum Access {
    ReadOnly,
}
#[derive(PartialEq)]
enum EntryType {
    RESERVED,
}
struct Region {
    base: u64,
    length: u64,
    entry_type: EntryType,
}
struct Frames;
impl Frames {
    fn regions(&self) -> &[Region] {
        &[]
    }
}
mod paging {
    use super::*;
    pub fn device_cache() -> Result<(), ()> {
        Ok(())
    }
    pub fn leaf(p: u64, _: Access, _: ()) -> u64 {
        p
    }
    pub fn publish() {}
    pub fn invalidate(_: *mut Page) {}
    pub fn matches(a: u64, b: u64) -> bool {
        a == b
    }
}
thread_local! { static PAGE_MAC:core::cell::Cell<bool>=const {core::cell::Cell::new(false)}; }
#[derive(Default)]
struct Bus {
    alias:Option<u64>,
    pages: BTreeMap<u64, Box<Page>>,
    presente: Option<u64>,
    lectures: Vec<u64>,
    retrait_perdu: bool,
    mutation:Option<(u64,u64,u64)>,
    ecam: u64,
    secondaires:Vec<u8>,
}
impl Bus {
    fn mot(&mut self, p: u64, v: u64) {
        self.pages
            .entry(p & !4095)
            .or_insert_with(|| Box::new([0; 512]))[(p as usize & 4095) / 8] = v;
    }
    fn verifier_sans_alias(&self, _: &Frames, p: u64) -> Result<(), Error> {
        if self.alias==Some(p){return Err(Error::Verification)}
        Ok(())
    }
    fn insert(&mut self, _: &mut Frames, va: *mut Page, p: u64) -> Result<(), Error> {
        assert!(self.presente.replace(p).is_none());
        if p==0x84400000 {PAGE_MAC.set(true)}
        self.lectures.push(p);
        let contenu = self.pages.get(&p).map(|v| **v).unwrap_or_else(|| {
            assert!(
                (self.ecam..self.ecam + (1 << 20)).contains(&p) || self.secondaires.iter().any(|&b| p>>20 == (self.ecam>>20)+u64::from(b)),
                "accès imprévu {p:x}"
            );
            [u64::MAX; 512]
        });
        unsafe { va.write(contenu) }
        Ok(())
    }
    fn descriptor(&self, _: &Frames, _: *mut Page) -> Result<u64, Error> {
        garde_tas::lecture(self.presente.is_some());
        self.presente.ok_or(Error::Missing)
    }
    fn remove(&mut self, _: &mut Frames, _: *mut Page) -> Result<u64, Error> {
        garde_tas::lecture(false);
        if self.retrait_perdu {return Err(Error::Verification)}
        let p=self.presente.take().ok_or(Error::Missing)?;
        if let Some((cible,mot,v))=self.mutation {
            if p==cible {self.mot(mot,v);self.mutation=None;}
        }
        Ok(p)
    }
}
mod heap {
    use super::*;
    pub struct Memoire {
        pub frames: Frames,
        pub space: Bus,
    }
    thread_local! {pub static M:RefCell<Memoire>=RefCell::new(Memoire{frames:Frames,space:Bus::default()});}
    pub fn with_pages<T>(f: impl FnOnce(&mut Memoire) -> Result<T, Error>) -> Result<T, Error> {
        M.with_borrow_mut(f)
    }
}
fn fonction(devfn: u8, ident: u32, classe: u32) -> Fonction {
    Fonction {
        segment: 0,
        bus: 0,
        devfn,
        ident,
        classe,
        pont: None,
        pcie: None,
        config_eth: None,
    }
}
#[test]
fn decodeurs_jusqu_aux_registres_sans_gcd() {
    let _g=SERIE.lock().unwrap();
    for tiger in [false, true] {
        // Mots observés par la MOA sur le candidat 9a0de66a.
        let (h, pci, mch, cap, ep, dmi) = if tiger {
            (
                fonction(0, 0x9a148086, 0x06000001),
                0xc0000001u64,
                0xfedc0001u64,
                0xf2006410u64,
                0xfeda1001,
                0xfeda0001,
            )
        } else {
            (
                fonction(0, 0x19108086, 0x06000007),
                0xe0000001,
                0xfed10001,
                0x62012671,
                0xfed19001,
                0xfed18001,
            )
        };
        // Population réduite. TOLUD, extensions, cartes finales, VT BAR,
        // portées, registres DRHD et résultats ci-dessous sont des fixtures.
        let ecam = pci - 1;
        let mut b = Bus {
            ecam,
            ..Default::default()
        };
        b.mot(ecam, h.ident.into());
        b.mot(ecam + 8, h.classe.into());
        for (off, v) in [
            (0x40, ep),
            (0x48, mch),
            (0x60, pci),
            (0x68, dmi),
            (0xe0, cap << 32),
            (0xb8, 0x60000001 << 32),
        ] {
            b.mot(ecam + off, v);
        }
        if !tiger {
            // Chaîne synthétique de la famille de refus MSI, sans attribuer
            // un offset observé à un BDF physique.
            b.mot(ecam,u64::from(h.ident)|(1<<52));
            b.mot(ecam+0x30,0x80<<32);
            b.mot(ecam+0x80,16);
            b.mot(ecam+0x100,0x28010001);
            b.mot(ecam+0x280,0x1801000d);
            b.mot(ecam+0x180,0x1000f);
        }
        let mut fs = vec![h];
        let mut origines = Vec::new();
        let mut pci_cpu = Vec::new();
        let mut fixes = vec![];
        let mut ajouter = |base: u64, n: u64, champs: [u8; 8]| {
            for v in [base, base, n] {
                origines.extend(v.to_le_bytes());
            }
            origines.extend(champs);
            for v in [base, n] {
                pci_cpu.extend(v.to_le_bytes());
            }
        };
        if tiger {
            let spi = fonction(253, 0xa0a48086, 0x0c800020);
            fs.push(spi);
            let cfg = ecam + (253 << 12);
            b.mot(cfg, u64::from(spi.ident) | (0x402 << 32));
            b.mot(cfg + 8, spi.classe.into());
            b.mot(cfg + 16, 0xfe010000);
            ajouter(0xfe010000, 4096, [0, 0, 0, 253, 5, 6, 16, 0]);
            fixes.resize(24, 0);
            fixes[..8].copy_from_slice(&0xfe010000u64.to_le_bytes());
            fixes[8..12].copy_from_slice(&0xfe010000u32.to_le_bytes());
            fixes[12..14].copy_from_slice(&0x402u16.to_le_bytes());
            fixes[17] = 253;
            b.mot(mch - 1 + 0x7000, 0);
        }
        ajouter(0x6a000000, 0x1a420000, [0, 0, 0, 0, 0, 4, 0, 0]);
        let mut unites = CouvertureDeclaree {
            unites: vec![],
            reservations: vec![],
        };
        let roles = [
            Portee::Graphique,
            Portee::Defaut,
            Portee::Thunderbolt(0),
            Portee::Thunderbolt(1),
        ];
        for (i, off) in [0x5400, 0x5410, 0x7888, 0x7890]
            .into_iter()
            .take(if tiger { 4 } else { 2 })
            .enumerate()
        {
            // Bases DRHD déclarées du Dynabook. Activation et registres simulés.
            let p = if tiger {[0xfed90000,0xfed91000,0xfed84000,0xfed85000][i]}
                else {0xf1000000 + i as u64 * 4096};
            unites.unites.push(p);
            b.mot(mch - 1 + off, p | 1);
            b.mot(p, 0x10);
            b.mot(p + 8, 0x1234);
            b.mot(p + 16, 10);
            b.mot(p + 32, 0xdead0000); // Tout suivi de ce pointeur ferait échouer le banc.
        }
        heap::M.with_borrow_mut(|m| m.space = b);
        let r = Registre::lire(&origines, &pci_cpu, &fixes, &fs).unwrap();
        let ressources = Ressources { faits_pi:Some(&[]),
            pci: &pci_cpu,
            fixes: &pci_cpu[..if tiger { 16 } else { 0 }],
            plateforme: &[],
            interdits: &[],
            pi_complet: false,
            ecam_reserve: false,
            pont: Some((pci, mch)),
        };
        let mut carte = [0u8; 40];
        carte[8..16].copy_from_slice(&unites.unites[0].to_le_bytes());
        carte[24] = 1;
        let mcfg = [hardware::acpi::Ecam {
            base: ecam,
            segment: 0,
            first_bus: 0,
            last_bus: if tiger {88} else {255},
        }];
        let obs = mmio::Observation {
            traces:&mmio::Traces::default(),
            carte: &carte,
            pas: 40,
            unites: &unites,
            ecam: &mcfg,
            ressources: Some(ressources),
            exclusions: &[],
            pairs: None,
            natif: Some(r),
            fonctions: &fs,
        };
        if tiger {
            passage_ethernet(&obs,&origines,&pci_cpu,&fixes,ecam);
            // IMG_5689 donne le MCH, la première page, le type, les attributs,
            // les capacités et le bit image. Cartes EFI, producteur identifié,
            // PI des DRHD, lectures MCH/VT et réponses positives sont simulés.
            let b = mch - 1;
            let attr = 0x8000_0000_0000_0001u64;
            let caps = 0xc300_0000_0002_6001u64;
            let mut carte = Vec::new();
            let mut titres = Vec::new();
            let mut plages = Vec::new();
            for (p, n) in [
                unites.unites[2],
                unites.unites[3],
                unites.unites[0],
                unites.unites[1],
                b,
            ]
            .map(|p| (p, if p == b { 0x20000u64 } else { PAGE }))
            {
                for x in [11, p, 0, n / PAGE, attr] {
                    carte.extend(x.to_le_bytes());
                }
                for x in [p, n] {
                    plages.extend(x.to_le_bytes());
                }
                for x in [p, n, caps, attr, 3 | (33 << 32)] {
                    titres.extend(x.to_le_bytes());
                }
            }
            // Photographie 5689 agrandie. Runtime est sur ECAM. Sur MCH
            // seul UC est actif, contrairement au bit disponible dans caps.
            titres[184..192].copy_from_slice(&1u64.to_le_bytes());
            carte[192..200].copy_from_slice(&1u64.to_le_bytes());
            let cas = |t: &[u8], m: &[u8], ex: &[std::ops::Range<u64>], attendu: bool| {
                let pi = Ressources {
                    interdits: &plages,
                    faits_pi: Some(t),
                    pi_complet: true,
                    ..ressources
                };
                pi.verifier_faits().unwrap();
                let traces = mmio::Traces::default();
                let o = mmio::Observation {
                    ressources: Some(pi),
                    carte: m,
                    traces: &traces,
                    exclusions: ex,
                    ..obs
                };
                let pont = o.pont(&fs).unwrap();
                heap::M.with_borrow_mut(|m| m.space.lectures.clear());
                let d = o.decodeurs_vtd(&pont);
                assert_eq!(d.is_ok(), attendu, "{d:?}");
                if !attendu {
                    heap::M.with_borrow(|m| {
                        assert!(
                            !m.space
                                .lectures
                                .iter()
                                .any(|p| (b..b + 0x20000).contains(p) || unites.unites.contains(p))
                        )
                    });
                    return;
                }
                for i in [1, 0, 2, 3] {
                    let p = unites.unites[i];
                    let j = [2, 3, 0, 1].iter().position(|x| *x == i).unwrap();
                    let ok = matches!(t[40 * j + 36], 33 | 65);
                    heap::M.with_borrow_mut(|m| m.space.lectures.clear());
                    assert_eq!(o.drhd(p, Some(&pont), d.unwrap(), roles[i]).is_ok(), ok);
                    heap::M.with_borrow(|m| assert_eq!(m.space.lectures.contains(&p), ok));
                    assert!(!traces.doute.get());
                }
            };
            for code in [1u32, 2, 3, 5, 7, 9, 17, 33, 65, 129, 257, 513, 1025, 2049, 4097] {
                let mut t = titres.clone();
                t[196..200].copy_from_slice(&code.to_le_bytes());
                cas(&t, &carte, &[], matches!(code, 33 | 65));
            }
            for i in 0..4 {
                let mut t = titres.clone();
                t[40 * i + 36] = 1;
                cas(&t, &carte, &[], true);
            }
            for (i, v) in [(160, 6), (176, 1), (184, 16), (193, 32)] {
                let mut m = carte.clone();
                m[i] = v;
                cas(&titres, &m, &[], false);
            }
            cas(&titres, &carte[..160], &[], true);
            let mut brut = titres.clone();
            brut[196] = 1;
            cas(&brut, &carte[..160], &[], false);
            let mut runtime_pi = titres.clone();
            runtime_pi[191] = 128;
            cas(&runtime_pi, &carte[..160], &[], false);
            cas(&runtime_pi, &carte, &[], false);
            cas(&titres, &[&carte[..], &carte[160..]].concat(), &[], false);
            cas(&titres, &carte, &[b + 0x1f000..b + 0x20000], false);
            for (i, v) in [(176, 9), (184, 9), (185, 32), (192, 1)] {
                let mut t = titres.clone();
                t[i] = v;
                cas(&t, &carte, &[], false);
            }
            // Agrégation EFI simulée 90000 + 91000. Seule la page demandée
            // est mappée. Une portée discordante chez le voisin suffit au veto.
            let mut fusion = [&carte[..120], &carte[160..]].concat();
            fusion[104] = 2;
            let pi = Ressources {
                interdits: &plages,
                faits_pi: Some(&titres),
                pi_complet: true,
                ..ressources
            };
            let o = mmio::Observation {
                ressources: Some(pi),
                carte: &fusion,
                traces: &mmio::Traces::default(),
                ..obs
            };
            let h = o.pont(&fs).unwrap();
            let d = o.decodeurs_vtd(&h).unwrap();
            let p = unites.unites[1];
            let autre = unites.unites[0];
            let role = |a| {
                if a == p {
                    Ok(Portee::Defaut)
                } else {
                    Ok(Portee::Graphique)
                }
            };
            heap::M.with_borrow_mut(|m| m.space.lectures.clear());
            assert!(o.drhd_portees(p, Some(&h), d, role).is_ok());
            heap::M.with_borrow_mut(|m| {
                assert!(m.space.lectures.contains(&p) && !m.space.lectures.contains(&autre));
                m.space.lectures.clear();
            });
            assert!(o.drhd(p, Some(&h), d, Portee::Defaut).is_err());
            assert!(
                o.drhd_portees(p, Some(&h), d, |_| Ok(Portee::Defaut))
                    .is_err()
            );
            let mut tiers = titres.clone();
            tiers[116] = 1;
            let ko = mmio::Observation {
                ressources: Some(Ressources {
                    faits_pi: Some(&tiers),
                    ..pi
                }),
                ..o
            };
            assert!(ko.drhd_portees(p, Some(&h), d, role).is_err());
            let mut trou = fusion.clone();
            trou[104] = 3;
            assert!(
                mmio::Observation { carte: &trou, ..o }
                    .drhd_portees(p, Some(&h), d, role)
                    .is_err()
            );
            heap::M.with_borrow(|m| assert!(!m.space.lectures.contains(&p)));
            println!(
                "IMG_5689 MCH image seule refusee avant mapping, producteurs simules DXE/pont, quatre vetos DRHD independants OK"
            );
        }

        // Le même chemin que la machine, avec des descripteurs explicitement synthétiques.
        let longueur=0x1000_0000u64;
        let plage=[ecam.to_le_bytes(),longueur.to_le_bytes()].concat();
        let mut runtime=[0u8;40];
        runtime[0]=11;
        runtime[8..16].copy_from_slice(&ecam.to_le_bytes());
        runtime[24..32].copy_from_slice(&(longueur/4096).to_le_bytes());
        runtime[32]=1;
        runtime[39]=128;
        let msi=mmio::Observation{carte:&runtime,..obs};
        assert!(msi.pont(&fs).is_ok());
        if !tiger {
            let h=msi.pont(&fs).unwrap();
            assert_eq!(msi.recenser(&h).unwrap().retour,Some(((0,0,0),0x280,0x180)));
            let d=msi.decodeurs_vtd(&h).unwrap();
            for (&p,role) in unites.unites.iter().zip(roles){msi.drhd(p,Some(&h),d,role).unwrap();}
            assert!(msi.traces.retraits.get()>0 && !msi.traces.doute.get());
        }
        let trace=msi.traces.efi.get().unwrap();
        assert_eq!((trace.base,trace.taille,trace.genre,trace.refus),(ecam,longueur,11,false));
        for (i,valeur) in [(0,5),(0,6),(0,0),(16,1),(24,1),(32,9),(33,32)] {
            let mut mauvais=runtime;
            mauvais[i]=valeur;
            assert!(mmio::Observation{carte:&mauvais,..obs}.pont(&fs).is_err());
        }
        for titulaire in [0u32,1,2,3,5,7,9] {
            let mut fait=[0u8;40];
            fait[..16].copy_from_slice(&plage);
            fait[16]=1;
            fait[32]=1;
            fait[36..].copy_from_slice(&titulaire.to_le_bytes());
            let pi=Ressources{interdits:&plage,faits_pi:Some(&fait),pi_complet:true,
                ecam_reserve:true,..ressources};
            pi.verifier_faits().unwrap();
            let test=mmio::Observation{ressources:Some(pi),..obs};
            assert_eq!(test.pont(&fs).is_ok(),matches!(titulaire,0|5|7|9));
            let f=pi.fait(0).unwrap();
            assert!(!f.compatible((ecam,4096),true));
            assert_eq!(f.compatible((ecam,longueur),false),titulaire==0);
            assert!(!(rapport::apertures::FaitPi {attributs:0x2001,..f}).compatible((ecam,longueur),true));
            assert!(!(rapport::apertures::FaitPi {capacites:9,..f}).compatible((ecam,longueur),true));
            if titulaire==9 {
                assert!(!(rapport::apertures::FaitPi {genre:3,..f}).compatible((ecam,longueur),true));
            }
            fait[0]=1;
            assert!(Ressources{faits_pi:Some(&fait),interdits:&plage,pi_complet:true,..ressources}
                .verifier_faits().is_err());
        }
        // L'image inconnue seule reste insuffisante. Le Dynabook rapporte
        // aussi la route recoupée (17). Carte EFI et réponses VT-d simulées.
        let mut fait=[0u8;40];
        fait[..16].copy_from_slice(&plage);
        fait[16..24].copy_from_slice(&0xc300000000026001u64.to_le_bytes());
        fait[24..32].copy_from_slice(&0x8000000000000001u64.to_le_bytes());
        fait[32]=3;
        for titulaire in [1,3,17] {
            fait[36]=titulaire;
            let pi=Ressources{interdits:&plage,faits_pi:Some(&fait),pi_complet:true,..ressources};
            pi.verifier_faits().unwrap();
            let test=mmio::Observation{ressources:Some(pi),carte:&runtime,..obs};
            if titulaire!=17 {assert!(test.pont(&fs).is_err());continue}
            heap::M.with_borrow_mut(|m|m.space.lectures.clear());
            let avant=test.traces.retraits.get();
            let h=test.pont(&fs).unwrap();
            let titres=test.decodeurs_vtd(&h).unwrap();
            // Même ordre que le diagnostic, unité par défaut d'abord.
            for i in [1,0,2,3].into_iter().take(unites.unites.len()) {
                let p=unites.unites[i];
                let (_,v)=test.drhd(p,Some(&h),titres,roles[i]).unwrap();
                assert_eq!((v.version,v.cap,v.ecap,v.gsts,v.fsts),(16,0x1234,10,0,0));
                assert_eq!((v.racine,v.file,v.interruptions),(true,Some(false),Some(false)));
            }
            heap::M.with_borrow(|m|{
                let pages=&m.space.lectures;
                assert_eq!(pages.len(),test.traces.retraits.get()-avant);
                assert!(m.space.presente.is_none() && !test.traces.doute.get());
                assert!(!pages.contains(&0xfe010000) && !pages.contains(&0xdead0000));
                assert!(pages.iter().all(|&p|!(ecam..ecam+longueur).contains(&p) ||
                    p<ecam+((u64::from(mcfg[0].last_bus)+1)<<20)));
                assert_eq!(pages.iter().find(|p|unites.unites.contains(p)),Some(&unites.unites[1]));
                println!("simulation PCIEXBAR={ecam:x} MCFG=0..{} DRHD={} retraits={}",
                    mcfg[0].last_bus,unites.unites.len(),pages.len());
            });
            // Deux puis quatre DRHD simulées, mêmes entrées, deux stratégies.
            let role=|p|unites.unites.iter().position(|&a|a==p).map(|i|roles[i]).ok_or("hors lot");
            let mut lot:Vec<_>=[1,0,2,3].into_iter().take(unites.unites.len())
                .map(|i|(unites.unites[i],Err("a lire"))).collect();
            let debut=test.traces.retraits.get();
            let avant:Vec<_>=lot.iter().map(|&(p,_)|(p,test.drhd_portees(p,Some(&h),titres,role))).collect();
            let separes=test.traces.retraits.get()-debut;
            let debut=test.traces.retraits.get();
            test.lot_drhd(Some(&h),Ok(titres),&mut lot,role);
            let groupes=test.traces.retraits.get()-debut;
            assert_eq!(lot,avant);
            assert!(groupes<separes && lot.iter().all(|x|x.1.is_ok()));
            println!("Frontieres simulees DRHD={} separes={separes} groupes={groupes}",lot.len());
            let gfx=unites.unites[0];
            heap::M.with_borrow_mut(|m|m.space.mot(gfx,0x70));
            test.lot_drhd(Some(&h),Ok(titres),&mut lot,role);
            assert!(lot[0].1.is_ok() && lot[1].1.is_err() && lot[2..].iter().all(|x|x.1.is_ok()));
            assert!(test.traces.versions.borrow().contains(&(gfx,0x70,0x70)));
            // Déplacement du décodeur pendant le deuxième accès. Annuler
            // également les admissions antérieures du lot et vider sa frontière.
            let changement=mmio::Observation{traces:&mmio::Traces::default(),..test};
            heap::M.with_borrow_mut(|m|{
                m.space.mot(gfx,0x30);
                m.space.mutation=Some((gfx,mch-1+0x5400,0));
            });
            changement.lot_drhd(Some(&h),Ok(titres),&mut lot,role);
            assert!(lot.iter().all(|x|x.1.is_err()));
            assert!(changement.traces.refus_pci.get().is_some());
            heap::M.with_borrow_mut(|m|{
                assert!(m.space.mutation.is_none() && m.space.presente.is_none());
                m.space.mot(gfx,0x10);
                m.space.mot(mch-1+0x5400,gfx|1);
            });
            let conflit=[ecam+longueur-4096..ecam+longueur];
            assert!(mmio::Observation{exclusions:&conflit,..test}.pont(&fs).is_err());
            assert!(mmio::Observation{carte:&carte,..test}.pont(&fs).is_err());
            let court=[hardware::acpi::Ecam{base:ecam,segment:0,first_bus:0,last_bus:127}];
            assert!(mmio::Observation{ecam:&court,..test}.pont(&fs).is_ok());
            let trou=[hardware::acpi::Ecam{base:ecam,segment:0,first_bus:0,last_bus:0},
                hardware::acpi::Ecam{base:ecam,segment:0,first_bus:32,last_bus:88}];
            let sparse=mmio::Observation{ecam:&trou,..test};
            let sp=sparse.pont(&fs).unwrap();
            assert_eq!(sparse.recenser(&sp).unwrap().fonctions,fs.len());
            heap::M.with_borrow_mut(|m|m.space.lectures.clear());
            for bus in [1,31,89,255] {
                let mut f=fs[0]; f.bus=bus;
                assert!(sparse.config(&sp,&f,|_|Ok(())).is_err());
            }
            let fin=ecam+longueur-4096;
            let rm=CouvertureDeclaree{unites:unites.unites.clone(),
                reservations:vec![(0,Reservation{debut:fin,octets:4096})]};
            assert!(mmio::Observation{unites:&rm,..test}.pont(&fs).is_err());
            let bloc=[fin.to_le_bytes(),4096u64.to_le_bytes()].concat();
            assert!(mmio::Observation{ressources:Some(Ressources{plateforme:&bloc,..pi}),..test}.pont(&fs).is_err());
            for t in [7,9,10,11] {
                let mut autre=carte; autre[0]=t; autre[8..16].copy_from_slice(&fin.to_le_bytes());
                let collision=[runtime,autre].concat();
                assert!(mmio::Observation{carte:&collision,..test}.pont(&fs).is_err());
            }
            heap::M.with_borrow(|m|assert!(m.space.lectures.is_empty()));
            heap::M.with_borrow(|m|assert!(m.space.presente.is_none()));
        }
        let pont = obs.pont(&fs).unwrap();
        let titres = obs.decodeurs_vtd(&pont).unwrap();
        for (&p, role) in unites.unites.iter().zip(roles) {
            let (_, c) = obs.drhd(p, Some(&pont), titres, role).unwrap();
            assert_eq!((c.version, c.cap, c.ecap, c.racine), (16, 0x1234, 10, true));
        }
        let p = unites.unites[1];
        heap::M.with_borrow_mut(|m| m.space.lectures.clear());
        let interdits = [p..p + 4096];
        let conflit = mmio::Observation {
            exclusions: &interdits,
            ..obs
        };
        assert!(
            conflit
                .drhd(p, Some(&pont), titres, Portee::Defaut)
                .is_err()
        );
        assert!(obs.drhd(p, Some(&pont), titres, Portee::Graphique).is_err());
        heap::M.with_borrow_mut(|m| m.space.mot(mch - 1 + 0x5410, 0));
        assert!(obs.drhd(p, Some(&pont), titres, Portee::Defaut).is_err());
        heap::M.with_borrow(|m| {
            assert!(m.space.presente.is_none());
            assert!(!m.space.lectures.contains(&p));
        });
        // Un retrait non démontré interdit toute nouvelle insertion.
        heap::M.with_borrow_mut(|m|{m.space.lectures.clear();m.space.retrait_perdu=true;});
        assert!(obs.pont(&fs).is_err());
        assert!(obs.traces.doute.get());
        assert!(obs.pont(&fs).is_err());
        heap::M.with_borrow(|m|assert_eq!(m.space.lectures,[ecam]));
    }
}

#[path="rejeu_bar/populations.rs"]
mod populations;

#[path="rejeu_bar/virtualisation.rs"]
mod virtualisation;
#[path="rejeu_bar/constructeurs.rs"]
mod constructeurs;
#[path="rejeu_bar/inactives.rs"]
mod inactives;

#[path="rejeu_bar/canaux.rs"]
mod canaux_tests;
#[path="rejeu_bar/confinement_dpc.rs"]
mod confinement_dpc;

#[path="confinement_tests.rs"]
mod confinement;

// Bus, titres, BAR et états de gestion entièrement synthétiques.
// Même route de lecture et mêmes retraits que le diagnostic du Live.
fn passage_ethernet(
    obs: &mmio::Observation<'_>,
    origines: &[u8],
    cpu: &[u8],
    fixes: &[u8],
    ecam: u64,
) {
    let mac = fonction(254, 0x15fc8086, 0x02000020);
    let mut fs = obs.fonctions.to_vec();
    fs.push(mac);
    let cfg = ecam + (254 << 12);
    let base = 0x84400000u64;
    let n = 0x20000u64;
    let plage = [base.to_le_bytes(), n.to_le_bytes()].concat();
    let mut pci = cpu.to_vec();
    pci.extend(&plage);
    let mut titres = origines.to_vec();
    titres.extend(base.to_le_bytes());
    titres.extend(&plage);
    titres.extend([0, 0, 0, 254, 1, 1, 16, 0]);
    let r = Registre::lire(&titres, &pci, fixes, &fs).unwrap();
    assert_eq!(r.bar_ethernet((0, 0, 254), None, base), Ok(n));
    assert!(r.bar_ethernet((0, 0, 254), Some((0, 0, 1)), base).is_err());
    assert!(r.bar_ethernet((0, 0, 253), None, base).is_err());
    let mots = vec![
        (0, mac.ident),
        (4, 0x100006),
        (8, mac.classe),
        (12, 0),
        (16, base as u32),
        (52, 0xc8),
        (0xc8, 0xc823d001),
        (0xd0, 0x800005),
    ];
    heap::M.with_borrow_mut(|m| {
        m.space.mot(cfg, u64::from(mac.ident) | (0x100006 << 32));
        m.space.mot(cfg + 8, mac.classe.into());
        m.space.mot(cfg + 16, base);
        m.space.mot(cfg + 48, 0xc8 << 32);
        m.space.mot(cfg + 0xc8, 0xc823d001);
        m.space.mot(cfg + 0xd0, 0x800005);
        m.space.mot(base, 0);
        m.space.mot(base + 0x5b50, 0x8000 << 32);
    });
    let mut photo = rapport::photo_decodeurs::Photo::default();
    photo.hote = [Some((0, 0, 0)); 2];
    photo.voisins = [[Some(0); 3]; 2];
    photo.vt = [[Some(0); 7]; 2];
    let facts = [base, n, 1, 1, 3 | (33 << 32)]
        .map(u64::to_le_bytes)
        .concat();
    // Un fragment supplémentaire de PI qui touche seulement la
    // deuxième page doit bloquer la première lecture du MAC.
    let mut chevauchement = plage.clone();
    chevauchement.extend((base + 0x5800).to_le_bytes());
    chevauchement.extend(0x100u64.to_le_bytes());
    for cas in 0..7 {
        let traces = mmio::Traces::default();
        *traces.etendues.borrow_mut() = Some(vec![mmio::Etendue {
            adresse: (0, 0, 254),
            canaux: [None; 2],
            dpc: None,
            refus: None,
            detail: None,
            mots: mots.clone(),
            rcrb: vec![],
        }]);
        let occupe = cas == 1;
        let exclusions = [base + 0x5000..base + 0x6000];
        let o = mmio::Observation {
            traces: &traces,
            fonctions: &fs,
            natif: Some(r),
            exclusions: if cas == 2 { &exclusions } else { &[] },
            ressources: Some(Ressources {
                pci: &pci,
                plateforme: if occupe {
                    &[]
                } else if cas == 6 {
                    &chevauchement
                } else {
                    &plage
                },
                interdits: if occupe { &plage } else { &[] },
                faits_pi: Some(if occupe { &facts } else { &[] }),
                pi_complet: true,
                ..obs.ressources.unwrap()
            }),
            ..*obs
        };
        let h = o.pont(&fs).unwrap();
        if cas == 3 {
            traces.refus_pci.set(Some("veto GM107"));
        }
        heap::M.with_borrow_mut(|m| {
            m.space.lectures.clear();
            m.space
                .mot(cfg + 0xc8, 0xc823d001 | if cas == 4 { 3 << 32 } else { 0 });
        });
        let mut sortie = vec![];
        o.relever_mac(&h, Ok(Default::default()), &photo, cas != 5, &mut sortie)
            .unwrap();
        assert_eq!(sortie.len(), 1);
        let s = &sortie[0].1;
        assert!(!s.contains("BAR0 RO stable"), "{s}");
        if cas == 0 {
            assert!(s.contains("enfant aussi annonce libre"), "{s}")
        }
        assert!(s.contains("DMA IRQ refuses") && !traces.doute.get());
        heap::M.with_borrow(|m| {
            for p in [base, base + 0x5000] {
                assert_eq!(
                    m.space.lectures.iter().filter(|&&x| x == p).count(),
                    0,
                    "{s}"
                );
            }
            assert_eq!(m.space.presente, None);
        });
    }
    let mut traces = mmio::Traces::default();
    let mut sortie=b"NOVAEBS1".to_vec();
    for n in [40u64,obs.pas as u64,obs.carte.len() as u64]{sortie.extend(n.to_le_bytes())}
    sortie.extend(obs.carte);
    traces.sortie=Some(mmio::sortie::recevoir(|s|{s.copy_from_slice(&sortie[..s.len()]);true}));
    *traces.etendues.borrow_mut() = Some(vec![mmio::Etendue {
        adresse: (0, 0, 254),
        canaux: [None; 2],
        dpc: None,
        refus: None,
        detail: None,
        mots,
        rcrb: vec![],
    }]);
    let o = mmio::Observation {
        traces: &traces,
        fonctions: &fs,
        natif: Some(r),
        ressources: Some(Ressources {
            pci: &pci,
            pi_complet: true,
            ..obs.ressources.unwrap()
        }),
        ..*obs
    };
    tester_delegation(&o, &photo);
    heap::M.with_borrow_mut(|m| {
        for p in [cfg, base, base + 0x5000] {
            m.space.pages.remove(&p);
        }
        m.space.lectures.clear();
    });
}

// Géométrie Dynabook. Propriétaire, gel, titre et registres simulés.
fn tester_delegation(obs: &mmio::Observation<'_>, photo: &rapport::photo_decodeurs::Photo) {
    use mmio::mac_passif::delegation::*;
    let e = Epoque {
        boot: [1; 32],
        generation: 1,
        cle_efi: 40,
        producteur: [3; 32],
    };
    let b = 0x84400000u64;
    let enfant = Enfant {
        racine: (0x6a000000, 0x1a420000),
        bar: (b, 0x20000),
        adresse: (0, 0, 254),
        ident: 0x15fc8086,
        classe: 0x02000020,
    };
    for cas in 0..32 {
        let e=Epoque{generation:cas as u64+1,..e};
        obs.traces
            .refus_pci
            .set((cas == 19).then_some("veto GM107"));
        let code = if cas == 1 { 1 } else { 4097u64 };
        let faits = [
            enfant.racine.0,
            enfant.racine.1,
            0xc300000000026001,
            if cas == 2 { 8 } else { 1 },
            3 | (code << 32),
        ]
        .map(u64::to_le_bytes)
        .concat();
        let mut autre = obs.carte.to_vec();
        autre[0] ^= 1;
        let conflit = [(b + 0x1ffff, 1)];
        let partiel = [(b + 0x5800).to_le_bytes(), 256u64.to_le_bytes()].concat();
        let exclusion = [b + 0x1f000..b + 0x20000];
        let o = mmio::Observation {
            exclusions: if cas == 17 { &exclusion } else { &[] },
            ressources: Some(Ressources {
                interdits: &faits[..16],
                faits_pi: Some(&faits),
                plateforme: if cas == 16 { &partiel } else { &[] },
                ..obs.ressources.unwrap()
            }),
            ..*obs
        };
        let mut t = Etat {
            epoque: e,
            carte: obs.carte,
            pas: obs.pas,
            enfant,
            concurrents: &[],
        };
        match cas {
            3 => t.carte = &autre,
            28 => t.epoque.cle_efi+=1,
            29 => t.concurrents=&conflit,
            4 => t.concurrents = &conflit,
            5 => t.enfant.bar.1 -= 4096,
            6 => t.epoque.cle_efi += 1,
            7 => t.epoque.boot = [2; 32],
            9 => t.enfant.adresse.2 -= 1,
            12 => t.epoque.producteur = [0; 32],
            13 => t.enfant.racine.1 -= 4096,
            15 => t.enfant.ident ^= 1,
            _ => (),
        }
        PAGE_MAC.set(false);
        let verifier = || {
            // Interruption après pose de la première page, avant la fin du relevé.
            if PAGE_MAC.get() {
                if cas == 10 {
                    return Err("interruption");
                }
                if cas == 18 {
                    return Ok(Epoque { cle_efi: 41, ..e });
                }
            }
            Ok(e)
        };
        // Seul le modèle fournit le gel de plateforme. Essais sans cession OEM.
        let preuve=|condition,bar| {
            assert!(bar==enfant);
            if matches!((cas,condition),(21,Protection::SortieServices)|(22,Protection::FinProducteurBoot)
                |(23,Protection::AgentsPersistantsExclus)|(24,Protection::MemoireContinue)
                |(25,Protection::RouteEtCacheExclusifs)) || cas==26 && PAGE_MAC.get(){
                return Err("preuve native absente")
            }
            Ok(if cas==27 {Epoque{generation:2,..e}}else{e})
        };
        let mut g=unsafe{Gel::recevoir(t,&verifier)};
        let ep=if cas==28{Epoque{cle_efi:41,..e}}else{e};
        let natif=(cas>=20).then(||(enfant.adresse,unsafe{
            Autorite::detenue(ep,if cas==29{&conflit}else{&[]},&verifier,&preuve)
        }));
        if cas == 8 {
            let mut premier = vec![];
            o.relever_avec_titre(
                &o.pont(o.fonctions).unwrap(),
                Ok(Default::default()),
                photo,
                true,
                &mut premier,
                None,
                Some((enfant.adresse, &mut g)),
            )
            .unwrap();
            assert!(premier[0].1.contains("BAR0 RO stable"));
        }
        heap::M.with_borrow_mut(|m| {
            m.space.lectures.clear();
            m.space.alias = (cas == 11 || cas==30).then_some(b + 0x1f000)
        });
        let mut sortie = vec![];
        o.relever_avec_titre(
            &o.pont(o.fonctions).unwrap(),
            Ok(Default::default()),
            photo,
            true,
            &mut sortie,
            natif,
            if cas == 14 || (cas>=20 && cas!=31) {
                None
            } else {
                Some((enfant.adresse, &mut g))
            },
        )
        .unwrap();
        let s = &sortie[0].1;
        if cas == 0 {
            assert!(
                s.contains("5b54=00008000") && s.contains("indice gestion true"),
                "{s}"
            )
        }
        if cas == 8 {
            assert!(s.contains("deja consommee"), "{s}")
        }
        if cas == 14 {
            assert!(s.contains("32/32") && s.contains("gel absent"), "{s}")
        }
        assert_eq!(s.contains("BAR0 RO stable"),cas==0,"cas {cas} {s}");
        assert_eq!(s.contains("BAR0 RO instantane"),cas==20,"cas {cas} {s}");
        if cas==20 {
            assert!(s.contains("32/32"));
            for mot in ["8=","d0=","100=","400=","f00=","5820=","5b54=","5f04="] {
                assert_eq!(s.matches(&format!(" {mot}")).count(),1);
            }
        }
        heap::M.with_borrow_mut(|m| {
            let pages: Vec<_> = m
                .space
                .lectures
                .iter()
                .copied()
                .filter(|p| (b..b + 0x20000).contains(p))
                .collect();
            assert_eq!(
                pages,
                match cas {
                    0 => vec![b, b + 0x5000, b, b + 0x5000],
                    20=>vec![b,b+0x5000],
                    10 | 18 | 26 => vec![b],
                    _ => vec![],
                },
                "cas {cas} {s}"
            );
            assert_eq!(m.space.presente, None);
            if std::env::var_os("NOVA_PREUVE_DELEGATION").is_some() {
                println!(
                    "BAR-test {cas:02} pages={pages:x?} {}",
                    s.lines().last().unwrap()
                );
            }
            m.space.alias = None;
        });
    }
}
