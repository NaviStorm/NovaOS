// SPDX-License-Identifier: MIT
//! Même Observation que dans le noyau. Seuls les périphériques, les entrées
//! ACPI et la mémoire de la machine sont synthétiques. Une seule épreuve utilise
//! la fenêtre statique. Les permissions CPU sont vérifiées séparément sous Q35.
#![allow(dead_code)]
extern crate alloc;
extern crate self as novaos_vtd_multi;
use std::cell::RefCell;
use std::collections::BTreeMap;
#[path = "../../kernel/src/hardware/physical_dma/lecture.rs"]
mod lecture;
#[path = "../../kernel/src/memory/mmio_passif.rs"]
mod mmio;
mod rapport;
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
static mut FENETRE: Page = [0; 512];
const SCRATCH: *mut Page = &raw mut FENETRE;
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
#[derive(Default)]
struct Bus {
    pages: BTreeMap<u64, Box<Page>>,
    presente: Option<u64>,
    lectures: Vec<u64>,
    ecam: u64,
}
impl Bus {
    fn mot(&mut self, p: u64, v: u64) {
        self.pages
            .entry(p & !4095)
            .or_insert_with(|| Box::new([0; 512]))[(p as usize & 4095) / 8] = v;
    }
    fn verifier_sans_alias(&self, _: &Frames, _: u64) -> Result<(), Error> {
        Ok(())
    }
    fn insert(&mut self, _: &mut Frames, va: *mut Page, p: u64) -> Result<(), Error> {
        assert!(self.presente.replace(p).is_none());
        self.lectures.push(p);
        let contenu = self.pages.get(&p).map(|v| **v).unwrap_or_else(|| {
            assert!(
                (self.ecam..self.ecam + (1 << 20)).contains(&p),
                "accès imprévu {p:x}"
            );
            [u64::MAX; 512]
        });
        unsafe { va.write(contenu) }
        Ok(())
    }
    fn descriptor(&self, _: &Frames, _: *mut Page) -> Result<u64, Error> {
        self.presente.ok_or(Error::Missing)
    }
    fn remove(&mut self, _: &mut Frames, _: *mut Page) -> Result<u64, Error> {
        self.presente.take().ok_or(Error::Missing)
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
            let p = 0xf1000000 + i as u64 * 4096;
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
            last_bus: 255,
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
        // Le titulaire 1 du relevé reste insuffisant. Le bit 16 est
        // synthétique, comme la carte EFI complète et les réponses VT-d.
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
            let h=test.pont(&fs).unwrap();
            let titres=test.decodeurs_vtd(&h).unwrap();
            for (&p,role) in unites.unites.iter().zip(roles) {
                let (_,v)=test.drhd(p,Some(&h),titres,role).unwrap();
                assert_eq!((v.version,v.cap,v.ecap,v.gsts,v.fsts),(16,0x1234,10,0,0));
            }
            let conflit=[ecam+longueur-4096..ecam+longueur];
            assert!(mmio::Observation{exclusions:&conflit,..test}.pont(&fs).is_err());
            assert!(mmio::Observation{carte:&carte,..test}.pont(&fs).is_err());
            let court=[hardware::acpi::Ecam{base:ecam,segment:0,first_bus:0,last_bus:127}];
            assert!(mmio::Observation{ecam:&court,..test}.pont(&fs).is_err());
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
    }
}
