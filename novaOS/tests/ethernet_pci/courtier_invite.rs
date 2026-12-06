// SPDX-License-Identifier: MIT
//! Banc exclusivement CPU, dans un autre processus Ring 3, sans bail matériel.
//! Le périphérique lit les octets du descripteur et le pair compose le retour Ethernet.
#![no_std]
#![no_main]
#![allow(dead_code)]
// Le binaire autonome réutilise la même enveloppe que la bibliothèque v1.
extern crate self as ethernet_v1;
#[path="../ethernet_v1/wire.rs"]
pub mod wire;
const _:()=assert!(wire::FRAME==canal::FRAME);
#[path = "../../user/ethernet/canal.rs"]
mod canal;
#[path = "../../user/storage/runtime.rs"]
mod runtime;
use canal::{Canal, FRAME, require};
use runtime::*;
const NIC: u64 = 0x4554485043490002;
const LOCAL: [u8; 6] = [0x52, 0x54, 0, 0x12, 0x34, 0x56];
const PAIR: [u8; 6] = [2, 0x4e, 0x56, 0, 0, 1];
fn word(s: &[u8]) -> u64 {
    u64::from_le_bytes(s[..8].try_into().unwrap())
}
// Ces pages sont la RAM privée du modèle, sans aucun mapping matériel.
// Le code des accès volatils et de la séquence est celui du courtier.
#[path="../../kernel/src/hardware/physical_dma/port_oem.rs"]
mod port_oem;
use port_oem::{Ordre,Port};
#[repr(C,align(4096))]
struct Pages([u32;8192]);
static mut MAC:Pages=Pages([0;8192]);
#[repr(C,align(4096))]
struct Configuration([u32;1024]);
static mut CFG:Configuration=Configuration([0;1024]);
const fn titres(id:u32,cr:u32)->[(u16,u32);7]{
    [(0,id),(4,0x100402),(8,cr),(12,0),(16,0x8000),(52,0x80),(128,0x30001)]
}
static TGP:[(u16,u32);7]=titres(0x15fc8086,0x02000020);
static ALX:[(u16,u32);7]=titres(0xe0a11969,0x02000010);
fn mot_mac(o:usize,x:u32) {
    unsafe { core::ptr::addr_of_mut!(MAC).cast::<u32>().add(o/4).write_volatile(x); }
}
#[path="../../user/killer-e2400/profil.rs"] mod geometrie;
#[path="../../user/ethernet-pci/domaine.rs"] mod domaine;
#[path="../../user/ethernet-pci/silicium.rs"] mod silicium;
#[path="../../user/ethernet-pci/registres.rs"] mod registres;
#[path="../../user/ethernet-pci/offre.rs"] mod offre;
#[path="../../kernel/src/hardware/physical_dma/suivi_irq.rs"] mod suivi_irq;
struct Modele {
    profil:selection::Profil,
    notifications:suivi_irq::Suivi,
    lots_tx:u64,
    port:Option<Port<'static,Bail>>,
    registre_garde: u32,
    generation: u64,
    transition: Option<[u32; 2]>,
    isole: bool,
    gele: bool,
    faute: u64,
    injecte: bool,
    intel: bool,
    id: u32,
    revision: u8,
    base: usize,
    nego: bool,
    signal_lien: bool,
    moteurs: usize,
    arret: usize,
    actif: bool,
    tx: u64,
    termine: u64,
    rx: u64,
    pretes: u64,
    irq: u32,
    desc_tx: [[u8; 16]; 8],
    trames: [[u8; FRAME]; 8],
    longueurs: [usize; 8],
}
#[path = "../../user/ethernet-pci/producteur.rs"]
mod production;
#[path = "../../user/ethernet-pci/selection.rs"]
mod selection;
use production::{Bail, Preuve, Source, Variante};

// Source synthétique confinée au banc sans matériel. Le gestionnaire
// conserve séparément son veto si des descripteurs restent prêtés.
use production::prise::{Garde, Prise, Solde};

// Le modèle possède ses compteurs indépendants des déclarations Ring 3.
// Aucune de ces preuves simulées ne peut être importée par le noyau.
impl Garde for Modele {
    fn pci(&self, b: Bail) -> Option<(u32, u32)> {
        (self.courant() == Some(b)).then_some((self.id, 0x02000000 | u32::from(self.revision)))
    }
    fn exclusive(&self, b: Bail) -> bool {
        !self.isole && self.courant() == Some(b)
    }
    fn commuter(&mut self, b: Bail, seq: u64, a: u32, z: u32) -> bool {
        if !self.exclusive(b) || self.sequence(b) != Some(seq) || self.registre_garde != a {
            return false;
        }
        let couple = if self.intel { (0, 32) } else { (0x402, 2) };
        let attendu = if self.gele {
            (couple.1, couple.0)
        } else {
            couple
        };
        if (a, z) != attendu {
            return false;
        }
        let ordre=if self.gele {Ordre::Rendre}else{Ordre::Prendre};
        // L'ancien protocole de l'acteur modélise INTx. Le courtier
        // matériel fermé maintient le bit de masquage dans sa page ECAM.
        let paire=if self.intel {[a,z]}else{[0x402;2]};
        if self.port.as_mut().and_then(|p|p.appliquer(&b,ordre,Some(paire))).is_none(){return false}
        self.registre_garde = z;
        self.generation += 2;
        self.transition = Some([a, z]);
        true
    }
    fn apres_revocation(&self, b: Bail) -> Option<Solde> {
        (self.exclusive(b)
            && self.gele
            && self.irq == 0
            && self.tx == self.termine
            && self.tx == self.rx)
            .then_some(Solde {
                consomme: self.rx,
                produit: self.pretes,
                autres: 0,
            })
    }
    fn isoler(&mut self, _: Bail) {
        self.notifications.bloquer();
        self.isole = true
    }
}
impl Source for Modele {
    // Modèle mono-acteur sans mutation concurrente pendant l'emprunt.
    fn sequence(&self, b: Bail) -> Option<u64> {
        // Deux intervalles immuables du modèle, avant programmation et
        // après arrêt. Aucune séquence utilisable durant les transferts.
        if self.courant() != Some(b) {
            return None;
        }
        if self.isole {
            return None;
        }
        if !self.actif && self.base == 0 {
            Some(self.generation)
        } else if self.actif && self.arret == if self.intel { 3 } else { 4 } {
            Some(self.generation)
        } else {
            None
        }
    }
    fn courant(&self) -> Option<Bail> {
        let profil = match self.profil {
            selection::Profil::AlxB0 => Variante::Alx,
            selection::Profil::I219Tgp => Variante::Tgp,
            _ => return None,
        };
        Some(Bail {
            boot: [config(7), config(8)],
            ids: [1, config(5), config(9), config(18), config(6)],
            profil,
            phy: 0x12345001,
            taille: 0x20000,
        })
    }
    fn constate(&self, b: Bail, p: Preuve) -> bool {
        self.courant() == Some(b)
            && match p {
                Preuve::Invalidations => self.actif && self.arret == if self.intel { 3 } else { 4 },
                Preuve::Pages => !self.actif && self.base == 0,
                Preuve::Drainage => self.tx == self.termine && self.tx == self.rx,
                // Sources synthétiques du modèle fermé. Aucun droit physique.
                Preuve::Mac | Preuve::Phy => self.port.is_some() && !self.isole,
                Preuve::Domaine | Preuve::MsiRemappe => !self.isole && !self.notifications.incident(),
                Preuve::IrqMasquee | Preuve::Purge => self.irq==0 && !self.notifications.ouvert() && !self.notifications.incident(),
            }
    }
    fn commande(&self) -> Option<u16> {
        Some(if self.intel {
            2
        } else {
            self.registre_garde as u16
        })
    }
    fn registre(&self, o: u32) -> Option<u32> {
        match (self.intel, o) {
            (true, 0xf00 | 0x5f04 | 0xd0 | 0x100 | 0x400 | 8 | 0x5820 | 0x5b54)
            | (false, 0x1604 | 0x15a0 | 0x1590 | 0x1480 | 0x1410) => {
                Some(unsafe {core::ptr::addr_of!(MAC).cast::<u32>().add(o as usize/4).read_volatile()})
            }
            _ => None,
        }
    }
    fn identite_phy(&self) -> Option<u32> {
        Some(0x12345001)
    }
    fn anneaux_pch(&self) -> Option<u16> {
        self.intel.then_some(0)
    }
    fn transition(&self, _: Bail) -> Option<[u32; 2]> {
        self.transition
    }
}

impl Modele {
    fn phy(&self) -> (u16, u32) {
        match self.id {
            0xe0a11969 => (0x1414, 0x07a00000),
            0x15fc8086 => (0x20, 0x08400000),
            0x10d38086 => (0x20, 0x08200000),
            _ => (0, 0),
        }
    }
    fn ident(&self) -> [u8; 66] {
        let mut m = [0; 66];
        m[0] = 1;
        m[1..5].copy_from_slice(&self.id.to_le_bytes());
        m[5] = self.revision;
        m[6..10].copy_from_slice(&0x020000u32.to_le_bytes());
        let (a, b) = if self.intel {
            (0x12005452u32, 0x80005634u32)
        } else {
            (0x00123456, 0x5254)
        };
        m[10..14].copy_from_slice(&a.to_le_bytes());
        m[14..18].copy_from_slice(&b.to_le_bytes());
        m[18..24].copy_from_slice(&PAIR);
        m[24..26].copy_from_slice(&[0x88, 0xb5]);
        for (i, v) in [
            0x1000u64,
            0x2000,
            if self.intel { 0 } else { 0x3000 },
            0x100000,
            0x200000,
        ]
        .iter()
        .enumerate()
        {
            m[26 + 8 * i..34 + 8 * i].copy_from_slice(&v.to_le_bytes());
        }
        m
    }
    fn propositions(&self, b: &[u8], tx: bool) -> Result<u8> {
        let (base,compteur)=if tx {(0x100000,self.tx)}else{(0x200000,self.pretes)};
        offre::verifier(self.profil,tx,base,compteur,FRAME,b).ok_or(REFUSED)
    }
    fn servir(&mut self, c: Canal) -> Result<()> {
        let mut prise: Option<Prise> = None;
        let mut suivi: Option<production::Suivi> = None;
        loop {
            let msg = c.recevoir(NIC)?;
            let b = &msg.payload[..msg.len as usize];
            require(!self.isole && !self.notifications.incident() && !self.gele &&
                b.first().is_some_and(|op|offre::permis(self.arret,*op)))?;
            match b {
                [1] => {
                    let mut ident = self.ident();
                    match self.faute {
                        1 => {
                            ident[5] ^= 1;
                            self.injecte = true;
                        }
                        3 => {
                            ident[1..5].fill(0xff);
                            self.injecte = true;
                        }
                        _ => {}
                    }
                    c.envoyer(NIC, &ident)?;
                    continue;
                }
                [10, 32, lo, hi, val @ ..] if val.len() == 4 && self.base < 10 && !self.actif => {
                    let expected = if self.intel {
                        [
                            (0x3800, 4096u32),
                            (0x3804, 0),
                            (0x3808, 4096),
                            (0x3810, 0),
                            (0x3818, 0),
                            (0x2800, 8192),
                            (0x2804, 0),
                            (0x2808, 4096),
                            (0x2810, 0),
                            (0x2818, 0),
                        ]
                    } else {
                        [
                            (0x1544, 0),
                            (0x1580, 4096),
                            (0x1584, 256),
                            (0x1540, 0),
                            (0x1550, 8192),
                            (0x1560, 256),
                            (0x1564, 2048),
                            (0x1568, 12288),
                            (0x1578, 256),
                            (0x1534, 1),
                        ]
                    };
                    require(
                        (
                            u16::from_le_bytes([*lo, *hi]),
                            u32::from_le_bytes(val.try_into().unwrap()),
                        ) == expected[self.base],
                    )?;
                    if self.base == 0 && self.id != 0x10d38086 {
                        suivi = Some(
                            prise
                                .as_ref()
                                .ok_or(REFUSED)?
                                .engager(self, suivi.take().ok_or(REFUSED)?)
                                .ok_or(REFUSED)?,
                        );
                    }
                    self.base += 1;
                }
                [18, 1, retrait, tour] if self.id != 0x10d38086 && *tour < 2 => {
                    // Le retrait des prêts RX exige encore la réconciliation finale.
                    require(
                        (*retrait == 0 && !self.actif && self.base == 0)
                            || (*retrait == 1
                                && self.actif
                                && self.arret == if self.intel { 3 } else { 4 }
                                && self.tx == self.termine
                                && self.tx == self.rx),
                    )?;
                    let (prochain, r) = suivi
                        .take()
                        .ok_or(REFUSED)?
                        .passage(self, *retrait == 1, *tour)
                        .ok_or(REFUSED)?;
                    suivi = Some(prochain);
                    c.envoyer(NIC, &r)?;
                    continue;
                }
                [14] if !self.actif && self.base == 0 => {
                    let mut r = [0; 37];
                    r[0] = 1;
                    r[1..5].copy_from_slice(&0x20000u32.to_le_bytes());
                    r[5] = 2;
                    r[7] = 2;
                    r[8] = 1;
                    // Identité fictive réservée au modèle CPU, distincte du relevé PCI.
                    for i in [9, 13, 17] {
                        r[i..i + 4].copy_from_slice(&0x12345001u32.to_le_bytes());
                    }
                    if let Some(b) = self.courant() {
                        require(suivi.is_none())?;
                        let (titre, g, route) = Prise::prendre(self, b).ok_or(REFUSED)?;
                        prise = Some(titre);
                        suivi = Some(g);
                        r = route;
                    }
                    match self.faute {
                        2 => {
                            r[17] ^= 1;
                            self.injecte = true;
                        }
                        6 => {
                            r[8] = 0;
                            self.injecte = true;
                        }
                        _ => {}
                    }
                    c.envoyer(NIC, if r[0] == 1 { &r[..29] } else { &r })?;
                    continue;
                }
                [11, lo, hi, mots @ ..] if mots.len() == 12 && self.base == 10 && !self.nego => {
                    let (bar, base) = self.phy();
                    require(u16::from_le_bytes([*lo, *hi]) == bar)?;
                    for (n, reg) in mots.chunks_exact(4).zip([0u32, 4, 9]) {
                        require(u32::from_le_bytes(n.try_into().unwrap()) == base | reg << 16)?;
                    }
                    c.envoyer(NIC, &[0, 0x10, 0xe1, 1, 0, 2])?;
                    continue;
                }
                [12, lo, hi, mots @ ..] if mots.len() == 4 && self.base == 10 && !self.nego => {
                    let (bar, _) = self.phy();
                    let write = match self.id {
                        0xe0a11969 => 0x07801200,
                        0x15fc8086 => 0x04401200,
                        0x10d38086 => 0x04201200,
                        _ => return Err(REFUSED),
                    };
                    require(
                        u16::from_le_bytes([*lo, *hi]) == bar
                            && u32::from_le_bytes(mots.try_into().unwrap()) == write,
                    )?;
                    self.nego = true;
                }
                [16, etape, lo, hi, mots @ ..]
                    if mots.len() == 8 && self.pretes == 8 && self.nego && !self.actif =>
                {
                    let champs = if self.intel {
                        [
                            (0x5008, 0x8000u32, 0x8000u32),
                            (0x100, !0, 0x04000002),
                            (0x400, !0, 0x400fa),
                            (0xd0, 0x85, 0x85),
                        ]
                    } else {
                        [
                            (0x15a0, 0xac000000, 0x80000000),
                            (0x1590, 0xa0, 0x20),
                            (0x1480, 0x0630fcef, 0x201ce3),
                            (0x1604, !0, 0x19000),
                        ]
                    };
                    require(usize::from(*etape) == self.moteurs && self.moteurs < champs.len())?;
                    require(
                        champs[self.moteurs]
                            == (
                                u16::from_le_bytes([*lo, *hi]),
                                u32::from_le_bytes(mots[..4].try_into().unwrap()),
                                u32::from_le_bytes(mots[4..].try_into().unwrap()),
                            ),
                    )?;
                    if self.port.is_some() {
                        let (o,_,v)=champs[self.moteurs];
                        mot_mac(o.into(),v);
                    }
                    self.moteurs += 1;
                }
                [13] if self.moteurs == 4 && !self.actif => {require(self.notifications.ouvrir())?;self.actif=true},
                [op @ (2 | 15)] if self.nego => {
                    if *op == 15 {
                        require(!self.signal_lien && !self.actif && self.pretes == 0)?;
                        self.signal_lien = true;
                        if self.faute == 8 {
                            self.injecte = true;
                        }
                    }
                    let mut r = [0, 0, 0x24, 0, 0, 0, 0, 0];
                    let v = if self.intel { 0x83u32 } else { 0xa800 };
                    r[4..].copy_from_slice(&v.to_le_bytes());
                    if !self.signal_lien || self.faute == 8 {
                        r[2] = 4;
                    }
                    c.envoyer(NIC, &r)?;
                    continue;
                }
                [4, ..] if self.base == 10 => {
                    self.propositions(b, false)?;
                    require(self.pretes - self.rx < 8)?;
                    self.pretes += 1;
                }
                [3, ..] if self.actif => {
                    let i = usize::from(self.propositions(b, true)?) % 8;
                    let taille = usize::from(u16::from_le_bytes([b[34], b[35]]));
                    let d = &b[11..27];
                    let n = if self.intel {
                        require(d[11] == 0xb && d[12] == 0)?;
                        u16::from_le_bytes([d[8], d[9]])
                    } else {
                        require(d[7] == 0x80)?;
                        u16::from_le_bytes([d[0], d[1]])
                    };
                    require(
                        (60..=FRAME).contains(&taille)
                            && taille == usize::from(n)
                            && self.tx - self.rx < 8
                            && self.tx < self.pretes,
                    )?;
                    self.desc_tx[i].copy_from_slice(d);
                    self.desc_tx[i][12] = 1;
                    let f = &mut self.trames[i][..taille];
                    c.prendre(1, f)?;
                    require(f[..6] == PAIR && f[6..12] == LOCAL && f[12..14] == [0x88, 0xb5])?;
                    f[..6].copy_from_slice(&LOCAL);
                    f[6..12].copy_from_slice(&PAIR);
                    let pos = if self.tx < 16 { 15 } else { 18 };
                    for v in &mut f[pos..] {
                        *v ^= 0xa5;
                    }
                    self.longueurs[i] = taille;
                    self.tx += 1;
                }
                [6, _] if self.actif => {
                    if self.termine == self.tx {
                        c.envoyer(NIC, &[0])?;
                        continue;
                    }
                    if self.faute == 7 {
                        self.injecte = true;
                        self.notifications.bloquer();
                        self.isole=true;
                        // La disparition du propriétaire ferme les capacités dérivées.
                        return Ok(());
                    }
                    let count = if self.intel {
                        self.termine + 1
                    } else {
                        self.tx
                    };
                    let mut r = [0; 31];
                    r[0] = 1;
                    self.notifications.signaler(true);
                    require(self.notifications.ouvert())?;
                    self.irq = if self.intel { 1 } else { 0x8000 };
                    r[1..5].copy_from_slice(&self.irq.to_le_bytes());
                    r[5..13].copy_from_slice(&count.to_le_bytes());
                    r[13] = if self.intel {
                        self.termine as u8
                    } else {
                        count as u8
                    };
                    r[15..].copy_from_slice(&self.desc_tx[self.termine as usize % 8]);
                    match self.faute {
                        4 => {
                            r[5..13].copy_from_slice(&(count + 1).to_le_bytes());
                            self.injecte = true;
                        }
                        5 => {
                            r[1..5].copy_from_slice(&0x40u32.to_le_bytes());
                            self.injecte = true;
                        }
                        _ => {}
                    }
                    self.lots_tx=self.lots_tx.checked_add(1).ok_or(REFUSED)?;
                    self.termine = count;
                    c.envoyer(NIC, &r[..if self.intel { 31 } else { 15 }])?;
                    continue;
                }
                [5] if self.actif => {
                    if self.rx == self.tx {
                        c.envoyer(NIC, &[0])?;
                        continue;
                    }
                    let i = self.rx as usize % 8;
                    let n = self.longueurs[i] as u16;
                    let mut r = [0; 32];
                    r[0] = 1;
                    self.notifications.signaler(true);
                    require(self.notifications.ouvert())?;
                    self.irq = if self.intel { 0x80 } else { 0x10000 };
                    r[1..5].copy_from_slice(&self.irq.to_le_bytes());
                    r[5..13].copy_from_slice(&(self.rx + 1).to_le_bytes());
                    r[13] = self.rx as u8;
                    r[14..16].copy_from_slice(&n.to_le_bytes());
                    if self.intel {
                        r[24] = 3;
                        r[28..30].copy_from_slice(&n.to_le_bytes());
                    } else {
                        r[16..20].copy_from_slice(
                            &(0x10000 | (u32::from(self.rx as u8) << 20)).to_le_bytes(),
                        );
                        r[28..].copy_from_slice(&(0x80000000 + u32::from(n) + 4).to_le_bytes());
                    }
                    self.rx += 1;
                    c.envoyer(NIC, &r)?;
                    c.offrir(1, &self.trames[i][..usize::from(n)])?;
                    continue;
                }
                [8, bits @ ..] if bits.len() == 4 && !self.intel => {
                    require(
                        self.irq != 0 && u32::from_le_bytes(bits.try_into().unwrap()) == self.irq,
                    )?;
                    self.irq = 0;
                }
                [17, i, lo, hi, rest @ ..] if self.actif && rest.len() == 8 => {
                    if self.arret==0 {require(self.notifications.geler())?;}
                    let intel = [(0xd8, !0u32, !0u32), (0x100, 2, 0), (0x400, 2, 0)];
                    let alx = [
                        (0x1604, !0u32, 0),
                        (0x15a0, 1 << 31, 0),
                        (0x1590, 32, 0),
                        (0x1480, 3, 0),
                    ];
                    let expect = if self.intel { &intel[..] } else { &alx[..] };
                    require(
                        usize::from(*i) == self.arret
                            && self.arret < expect.len()
                            && expect[self.arret]
                                == (
                                    u16::from_le_bytes([*lo, *hi]),
                                    u32::from_le_bytes(rest[..4].try_into().unwrap()),
                                    u32::from_le_bytes(rest[4..].try_into().unwrap()),
                                ),
                    )?;
                    if let Some(b)=self.courant() {
                        self.port.as_mut().ok_or(REFUSED)?.appliquer(&b,Ordre::Arreter(self.arret),None).ok_or(REFUSED)?;
                        if self.intel && self.arret==0 {
                            // Effet matériel IMC -> IMS simulé explicitement.
                            let imc=unsafe{core::ptr::addr_of!(MAC).cast::<u32>().add(0xd8/4).read_volatile()};
                            require(imc==u32::MAX)?;
                            mot_mac(0xd0,0);
                        }
                    }
                    self.arret += 1;
                    if self.arret == expect.len() {
                        // ICR lu dans le modèle Intel, acquittement explicite ALX.
                        if self.intel {
                            self.irq = 0
                        }
                        self.generation += 2;
                    }
                }
                [19, 1, plage @ ..] if plage.len() == 16 && self.actif && self.id != 0x10d38086 => {
                    // Dernière requête du canal. Plus aucune proposition ne sera exécutée.
                    self.gele = true;
                    let rx = [word(plage), word(&plage[8..])];
                    let bilan =
                        prise
                            .take()
                            .ok_or(REFUSED)?
                            .rendre(self, suivi.take().ok_or(REFUSED)?, rx);
                    require(
                        bilan == production::Bilan::RetraitCorrobore
                            && !self.isole
                            && self.registre_garde == if self.intel { 0 } else { 0x402 },
                    )?;
                    require(self.notifications.nombre()==self.lots_tx.checked_add(self.rx).ok_or(REFUSED)? && self.notifications.sceller())?;
                    self.actif = false;
                    return c.envoyer(NIC, &[0, 0]);
                }
                [9, 1] if self.id == 0x10d38086 && self.actif && self.arret == 3 => {
                    require(self.tx == self.rx && self.tx == self.termine && self.tx > 0)?;
                    self.actif = false;
                    return c.envoyer(NIC, &[0, 1]);
                }
                _ => return Err(REFUSED),
            }
            c.envoyer(NIC, &[0])?;
        }
    }
}
#[unsafe(no_mangle)]
extern "C" fn run() -> ! {
    let (id, revision) = match config(0) {
        1 => (0xe0a11969, 0x10),
        2 => (0x15fc8086, 0x20),
        3 => (0x10d38086, 0),
        _ => exit(DENIED),
    };
    let selection::Selection::Modele(profil)=selection::choisir(0x020000,id as u16,(id>>16) as u16,revision) else {exit(DENIED)};
    let mut m = Modele {
        profil,
        notifications:suivi_irq::Suivi::neuf(),
        lots_tx:0,
        port:None,
        registre_garde: if id == 0xe0a11969 { 0x402 } else { 0 },
        generation: 2,
        transition: None,
        isole: false,
        gele: false,
        faute: config(3),
        injecte: false,
        intel: profil.famille()==selection::Famille::E1000e,
        id,
        revision,
        base: 0,
        nego: false,
        signal_lien: false,
        moteurs: 0,
        arret: 0,
        actif: false,
        tx: 0,
        termine: 0,
        rx: 0,
        pretes: 0,
        irq: 0,
        desc_tx: [[0; 16]; 8],
        trames: [[0; FRAME]; 8],
        longueurs: [0; 8],
    };
    if let Some(b)=m.courant(){
        let cr=0x02000000 | u32::from(m.revision);
        unsafe {
            let titres=if m.intel {&TGP}else{&ALX};
            for &(o,v) in titres { CFG.0[usize::from(o)/4]=v; }
            if m.intel {mot_mac(0x5f04,4096);}
            m.port=Port::lier(b,core::ptr::addr_of_mut!(CFG) as usize,
                core::ptr::addr_of_mut!(MAC) as usize,32768,0x8000,id,cr,titres);
        }
        if m.port.is_none(){exit(DENIED)}
    }
    let res = Canal::new(config(2), config(1), config(1)).and_then(|c| m.servir(c));
    if res.is_err() {
        m.notifications.bloquer();
        m.isole = true;
    }
    if m.faute != 0 {
        let etat = match m.faute {
            1 | 2 | 3 | 6 => !m.actif && m.base == 0 && m.tx == 0,
            8 => !m.actif && m.nego && m.pretes == 0 && m.tx == 0,
            4 | 5 | 7 => m.actif && m.tx > 0 && m.pretes > 0,
            _ => false,
        };
        let coupure = if m.faute == 7 {
            res.is_ok()
        } else {
            res.is_err()
        };
        exit(if m.injecte && etat && coupure {
            OK
        } else {
            BAD_ARGUMENT
        });
    }
    exit(res.err().unwrap_or(OK))
}
