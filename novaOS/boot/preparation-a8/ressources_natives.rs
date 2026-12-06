// SPDX-License-Identifier: MIT
//! Attribution passive. Les tailles proviennent du relevé non destructif.
//! L'ECAM donne les occupants, les bases et la topologie après ExitBootServices.
use super::{Fonction, apertures, large};
use alloc::vec::Vec;
use core::cell::Cell;
type R<T> = Result<T, &'static str>;
pub type Adresse = (u16, u8, u8);
#[path="lecture_cpu.rs"]
pub mod lecture_cpu;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Nature {
    Ram,
    Reserve,
    Firmware,
    Pci,
    Fixe,
    Pont,
    Acpi,
    Mmio,
    Vtd,
    Protege,
    Inconnue,
}
impl Nature {
    pub fn efi(t: u32) -> Self {
        match t {
            7 => Self::Ram,
            0 => Self::Reserve,
            1..=6 => Self::Firmware,
            9 | 10 => Self::Acpi,
            11 => Self::Mmio,
            8 | 12..=15 => Self::Protege,
            _ => Self::Inconnue,
        }
    }
}

/// Une revendication porte sur une seule page. L'appelant doit déjà avoir
/// rapproché MCFG/PCIEXBAR, les deux MCHBAR ou le VT BAR et sa portée DMAR.
/// Les ressources de type inconnu restent des exclusions, jamais des titres.
pub struct Attribution {
    base: u64,
    fin: u64,
    proprietaire: Nature,
}
impl Attribution {
    pub fn page(base: u64, proprietaire: Nature) -> R<Self> {
        if base == 0
            || base % 4096 != 0
            || !matches!(proprietaire, Nature::Pci | Nature::Fixe | Nature::Vtd)
        {
            return Err("titre de page invalide");
        }
        Ok(Self {
            base,
            fin: base.checked_add(4096).ok_or("fin de page")?,
            proprietaire,
        })
    }
    pub fn opposer(&self, nature: Nature, b: u64, n: u64) -> R<()> {
        let fin = b
            .checked_add(n)
            .filter(|_| n != 0)
            .ok_or("ressource non bornee")?;
        if self.fin <= b || fin <= self.base {
            return Ok(());
        }
        match nature {
            Nature::Reserve | Nature::Mmio if b <= self.base && self.fin <= fin => Ok(()),
            Nature::Ram => Err("RAM sur aperture"),
            Nature::Firmware => Err("memoire firmware"),
            Nature::Acpi => Err("ressource ACPI"),
            Nature::Protege => Err("zone protegee"),
            Nature::Inconnue => Err("proprietaire indetermine"),
            Nature::Vtd if self.proprietaire != Nature::Vtd => Err("collision avec DMAR"),
            _ => Err("chevauchement de ressources"),
        }
    }
    pub fn carte_efi(&self, carte: &[u8], pas: usize) -> R<()> {
        if !(40..=256).contains(&pas) || carte.is_empty() || carte.len() % pas != 0 {
            return Err("taille carte EFI");
        }
        for e in carte.chunks_exact(pas) {
            self.opposer(
                Nature::efi(super::mot(e, 0)),
                large(e, 8),
                large(e, 24).checked_mul(4096).ok_or("taille EFI")?,
            )?;
        }
        Ok(())
    }
}

#[derive(Clone, Copy)]
struct Plage {
    cpu: u64,
    bus: u64,
    n: u64,
    titulaire: Adresse,
    registre: u8,
    source: u8,
    role: u8,
}
impl Plage {
    fn lire(e: &[u8]) -> Self {
        Self {
            cpu: large(e, 0),
            bus: large(e, 8),
            n: large(e, 16),
            titulaire: (u16::from_le_bytes([e[24], e[25]]), e[26], e[27]),
            source: e[28],
            role: e[29],
            registre: e[30],
        }
    }
    fn nature(self) -> Nature {
        match (self.source, self.role) {
            (5, _) => Nature::Fixe,
            (4, _) => Nature::Pont,
            (_, 0 | 5 | 6) => Nature::Inconnue,
            _ => Nature::Pci,
        }
    }
    fn touche(self, b: u64, fin: u64) -> bool {
        self.cpu < fin && b < self.cpu + self.n
    }
}

#[derive(Clone, Copy)]
pub struct Registre<'a> {
    octets: &'a [u8],
    fixes: &'a [u8],
}
impl<'a> Registre<'a> {
    fn plages(self) -> impl Iterator<Item = Plage> + 'a {
        self.octets.chunks_exact(32).map(Plage::lire)
    }
    pub fn lire(octets: &'a [u8], exclusions: &[u8], fixes: &'a [u8], fs: &[Fonction]) -> R<Self> {
        if octets.is_empty()
            || octets.len() % 32 != 0
            || exclusions.len() < octets.len() / 2
            || fixes.len() % 24 != 0
            || fixes.len() / 24 > octets.len() / 32
        {
            return Err("taille registre PCI");
        }
        let r = Self { octets, fixes };
        for (i, (e, (cpu, n))) in r.plages().zip(apertures::plages(exclusions)).enumerate() {
            if octets[i * 32 + 31] != 0
                || e.role > 6
                || (cpu, n) != (e.cpu, e.n)
                || n == 0
                || cpu.checked_add(n).is_none()
                || e.bus.checked_add(n).is_none()
                || (e.source == 5) != (i < fixes.len() / 24)
            {
                return Err("exclusion PCI incoherente");
            }
            if e.source == 0 {
                if e.registre != 0 || e.titulaire.1 != 0 || e.titulaire.2 != 0 {
                    return Err("racine PCI");
                }
                continue;
            }
            let f = fs
                .iter()
                .find(|f| (f.segment, f.bus, f.devfn) == e.titulaire)
                .ok_or("titulaire PCI absent")?;
            let ok = match e.source {
                1 => {
                    e.registre % 4 == 0
                        && (16..if f.pont.is_some() { 24 } else { 40 }).contains(&e.registre)
                        && n.is_power_of_two()
                        && e.bus % n == 0
                }
                4 => f.pont.is_some() && matches!(e.registre, 32 | 36) && e.role == 4,
                5 => {
                    let x = &fixes[i * 24..];
                    let bar = super::mot(x, 8);
                    e.registre == 16
                        && n == 4096
                        && e.bus == u64::from(bar & !4095)
                        && e.cpu == large(x, 0)
                        && e.titulaire == (u16::from_le_bytes([x[14], x[15]]), x[16], x[17])
                        && f.ident == 0xa0a48086
                        && matches!(e.role, 3 | 6)
                        && (e.role != 6
                            || (e.cpu == e.bus
                                && e.titulaire.0 == 0
                                && fs.iter().any(|h| {
                                    (h.segment, h.bus, h.devfn, h.ident, h.classe)
                                        == (0, 0, 0, 0x9a148086, 0x06000001)
                                })
                                && !r.plages().any(|w| {
                                    w.source == 0 && (w.cpu != w.bus || w.touche(cpu, cpu + n))
                                })))
                }
                _ => false,
            };
            if !ok
                || r.plages().take(i).any(|a| {
                    a.source != 0 && a.titulaire == e.titulaire && a.registre == e.registre
                })
            {
                return Err("proprietaire ou registre PCI ambigu");
            }
        }
        Ok(r)
    }

    // L'annexe conserve les deux espaces. Le profil System Agent ne prouve
    // que les routes directes. Aucun décalage implicite hors fenêtre.
    pub fn exclure(self, base: u64, n: u64) -> R<()> {
        let fin = base
            .checked_add(n)
            .filter(|_| n != 0)
            .ok_or("intervalle natif")?;
        for e in self.plages() {
            if e.cpu != e.bus {
                return Err("translation racine non corroboree");
            }
            if e.touche(base, fin) {
                return Err(match e.nature() {
                    Nature::Fixe => "conflit fixe chipset",
                    Nature::Pont => "fenetre de pont PCI",
                    Nature::Inconnue => "enveloppe incertaine en conflit",
                    _ => "ressource PCI en conflit",
                });
            }
        }
        Ok(())
    }

    /// Preuve partielle, sans accès matériel. Exiger un BAR propre et un seul
    /// producteur racine englobant. Un trou, un alias ou une traduction
    /// inconnue conserve le refus, même si le RID figure dans DMAR.
    pub fn bar_usb(self,a:Adresse,base:u64,n:u64)->R<()> {
        let fin=base.checked_add(n).filter(|_|base!=0 && n>=4096 && n.is_power_of_two() && base%n==0)
            .ok_or("xHCI | geometrie BAR0")?;
        let (mut propre,mut racines)=(0,0);
        for e in self.plages(){
            if e.bus!=e.cpu {return Err("xHCI | translation non etablie")}
            if !e.touche(base,fin){continue}
            if e.source==0 && e.titulaire.0==a.0 && e.role==4 && e.cpu<=base && fin<=e.cpu+e.n {
                racines+=1usize;
            }else if e.source==1 && e.titulaire==a && e.registre==16 && e.role==1 && e.cpu==base && e.n==n {
                propre+=1usize;
            }else{return Err("xHCI | titre ou recouvrement BAR0")}
        }
        if (propre,racines)!=(1,1){return Err("xHCI | BAR0 ou producteur racine non unique")}
        Ok(())
    }

    fn rapprocher(self, a: Adresse, v: &Vue, detail: &Cell<Option<Detail>>) -> R<()> {
        if v.i2c(a) && !v.spans[0].is_some_and(|(reg, _, n)| reg == 16 && n.is_none()) {
            v.decrire(detail,16,self.plages().find(|p|p.titulaire==a && p.registre==16));
            return Err("BAR0 Serial IO indetermine");
        }
        let mut vus = 0;
        for (reg, base, longueur) in v.spans.iter().flatten().copied() {
            v.decrire(detail, reg as usize, None);
            let e = self
                .plages()
                .find(|e| e.source != 0 && e.titulaire == a && e.registre == reg)
                .ok_or(if longueur.is_none() && base==0 {"BAR sans base | titre EFI absent"}
                       else {"decodeur vif sans borne"})?;
            v.decrire(detail, reg as usize, Some(e));
            if longueur.is_none() && base==0 {
                self.exclure_inactif(a,v,e)?;
                vus+=1;
                continue;
            }
            let i = (reg as usize - 16) / 4;
            if longueur.is_none() {
                let limite = match v.bruts[i] & 6 {
                    0 => 1u64 << 32,
                    2 => 1 << 20,
                    _ => u64::MAX,
                };
                if e.n < 16 || e.bus + e.n > limite {
                    return Err("taille EFI hors largeur BAR");
                }
                if v.redimension[i].is_some_and(|taille| taille != e.n) {
                    return Err("taille EFI et ReBAR discordantes");
                }
                if self.plages().any(|autre| {
                    matches!(autre.source, 1 | 5)
                        && (autre.titulaire != a || autre.registre != reg)
                        && autre.touche(e.cpu, e.cpu + e.n)
                }) {
                    return Err("chevauchement de deux BAR terminaux");
                }
            }
            if e.bus != base
                || longueur.is_some_and(|n| n != e.n)
                || (longueur.is_none() && !matches!(e.source, 1 | 5))
                || (longueur.is_some() && e.source != 4)
            {
                return Err("base ou fenetre PCI modifiee");
            }
            if e.source == 5
                && !self.fixes.chunks_exact(24).any(|x| {
                    large(x, 0) == e.cpu
                        && super::mot(x, 8) == v.bar0
                        && u16::from_le_bytes([x[12], x[13]]) == v.commande
                })
            {
                return Err("SPI instable");
            }
            vus += 1;
        }
        let attendues = || self.plages().filter(|e| e.source != 0 && e.titulaire == a);
        if attendues().count() != vus {
            if let Some(e) =
                attendues().find(|e| !v.spans.iter().flatten().any(|x| x.0 == e.registre))
            {
                v.decrire(detail, usize::from(e.registre), Some(e));
            }
            return Err("ressource PCI disparue");
        }
        detail.set(None);
        Ok(())
    }
}

/// Instantané du seul registre en cours. Jamais de seconde lecture de
/// diagnostic après une erreur ou après le retrait du mapping.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Detail {
    pub ident: u32,
    pub entete: u8,
    pub commande: u16,
    pub offset: usize,
    pub bas: u32,
    pub haut: Option<u32>,
    pub efi: Option<(u64, u64)>,
    pub rebar: Option<(usize, u32, u32)>,
    pub limites: Option<(u32, u32)>,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug, Default)]
pub struct Vue {
    entete: u8,
    // Mots 10h..2ch. Les fenêtres des ponts ont un rôle distinct.
    bruts: [u32; 8],
    rebar: [Option<(usize, u32, u32)>; 6],
    ident: u32,
    classe: u32,
    commande: u16,
    bar0: u32,
    pont: Option<(u8, u8, u8)>,
    // Six BAR de type 0 ou deux BAR et deux fenêtres de type 1.
    spans: [Option<(u8, u64, Option<u64>)>; 6],
    redimension: [Option<u64>; 6],
    pub msi: Option<u16>,
    pub msix: Option<u16>,
    pub pcie: bool,
    express: Option<u16>,
    // Uniquement produit par observer_cpu. Interdit toute utilisation active.
    pub opaque: Option<&'static str>,
    pub canaux: [Option<canaux::Resume>;2],
    pub declaration: Option<(u16,u8)> ,
    pub isolation: Option<capacites::Inventaire>,
    pub retour: Option<(u16, u16)>,
    irq_ambigu: bool,
    pm_i2c: Option<u32>,
    veille: Option<[u32;2]>,
}
impl Vue {
    fn decrire(&self, d: &Cell<Option<Detail>>, o: usize, e: Option<Plage>) {
        let i = (o - 16) / 4;
        let nb = if self.entete & 127 == 1 { 2 } else { 6 };
        let bas = self.bruts[i];
        let haut = (i + 1 < nb && bas & 7 == 4).then(|| self.bruts[i + 1]);
        d.set(Some(Detail {
            ident: self.ident,
            entete: self.entete,
            commande: self.commande,
            offset: o,
            bas,
            haut,
            efi: e.map(|x| (x.bus, x.n)),
            rebar: self.rebar[i],
            limites: (nb == 2 && o == 36 && bas & 15 == 1 && (bas >> 16) & 15 == 1)
                .then_some((self.bruts[6], self.bruts[7])),
        }));
    }
}
#[path = "ecam_passif.rs"]
pub mod capacites;
#[path = "sriov_passif.rs"]
pub mod sriov;
#[path = "bar_passif.rs"]
pub mod bar;
#[path = "constructeur.rs"]
pub mod constructeur;
#[path = "canaux.rs"]
pub mod canaux;
#[path = "extensions.rs"]
pub mod extensions;

// Une page de configuration par fonction. Marquer aussi les corps dont
// nous utilisons la géométrie, indépendamment de l'ordre des liens.
// Intel 100 PCH erratum 23, 200/mobile erratum 22. Deux DWORD,
// y compris lorsque le demi-mot réservé lu à +6 vaut zéro.
pub fn acs_separe(id:u32)->bool {
    id as u16 == 0x8086 && matches!(id>>16,
        0xa110..=0xa11f | 0xa167..=0xa16a | 0xa290..=0xa29f |
        0xa2e7..=0xa2ee | 0x9d10..=0x9d1b)
}
pub fn joindre_acs(cap:u32,ctl:u32)->Option<u32>{
    (cap & !0x1f == 0 && ctl & !cap == 0).then_some(cap | ctl<<16)
}

fn marquer(bits: &mut [u64; 16], p: usize, mots: usize) -> R<()> {
    if !(256..=4092).contains(&p) || p % 4 != 0 || mots > (4096 - p) / 4 {
        return Err("offset ou longueur PCIe");
    }
    for i in p / 4..p / 4 + mots {
        let b = 1u64 << (i % 64);
        if bits[i / 64] & b != 0 {
            return Err("cycle ou chevauchement PCIe");
        }
        bits[i / 64] |= b;
    }
    Ok(())
}

fn lire_une(
    convention_seule:bool,
    limite:Option<lecture_cpu::Frontiere>,
    l: &impl Fn(usize) -> u32,
    noter: &impl Fn(usize, u32),
    copie: &impl Fn(usize) -> u32,
    attendu: Option<Option<&Fonction>>,
    detail: &Cell<Option<Detail>>,
    vf: &Cell<Option<sriov::Releve>>,
    adresse: Option<Adresse>,
    fabricant: &Cell<Option<constructeur::Releve>>,
    dpc: &Cell<Option<extensions::Dpc>>,
) -> R<Option<Vue>> {
    dpc.set(None);
    vf.set(None);
    fabricant.set(None);
    detail.set(None);
    let id = l(0);
    if copie(0)!=u32::MAX && copie(0)!=id {return Err("identite ECAM instable");}
    noter(0, id);
    if id == u32::MAX {
        return Ok(None);
    }
    if matches!(id as u16, 0 | 0xffff | 1) {
        return Err("identite ECAM invalide");
    }
    if let Some(f) = attendu {
        if f.ok_or("fonction ECAM inattendue")?.ident != id {
            return Err("identite avant BAR");
        }
    }
    let etat = l(4);
    let entete_brute = l(12);
    let classe=l(8);
    noter(8,classe);
    noter(12,entete_brute);
    let mut v = Vue {
        ident: id,
        classe,
        commande: etat as u16,
        entete: (entete_brute >> 16) as u8,
        ..Vue::default()
    };
    detail.set(Some(Detail {
        ident: id,
        entete: v.entete,
        commande: v.commande,
        offset: 12,
        bas: entete_brute,
        haut: None,
        efi: None,
        rebar: None,
        limites: None,
    }));
    let type_entete = v.entete & 127;
    if type_entete > 1 || etat == u32::MAX || v.classe == u32::MAX {
        return Err("entete PCI opaque");
    }
    let pont = type_entete == 1;
    if attendu
        .flatten()
        .is_some_and(|f| f.classe != v.classe || f.pont.is_some() != pont)
    {
        return Err("classe ou entete avant BAR");
    }
    detail.set(None);
    if l(if pont { 56 } else { 48 }) & 1 != 0 {
        return Err("ROM PCI active");
    }
    let nb = if pont { 2 } else { 6 };
    let mut j = 0;
    while j < nb {
        let off = 16 + j * 4;
        let lo = l(off);
        noter(off,lo);
        v.bruts[j] = lo;
        if j == 0 {
            v.bar0 = lo;
        }
        // Le haut n'est accessible que pour une paire dans cet en-tête.
        if lo & 7 == 4 && j + 1 < nb {
            v.bruts[j + 1] = l(off + 4);
            noter(off+4,v.bruts[j+1]);
        }
        v.decrire(detail, off, None);
        if lo == u32::MAX {
            return Err("BAR illisible");
        }
        if lo & 1 != 0 {
            // Espace de ports distinct. Aucun titre MMIO, aucune E/S.
            if lo & 2 != 0 {
                return Err("bit reserve BAR IO");
            }
        } else if lo != 0 {
            let mut b = u64::from(lo & !15);
            match lo & 6 {
                0 => {}
                4 if j + 1 < nb => b |= u64::from(v.bruts[j + 1]) << 32,
                4 => return Err("BAR64 sans mot haut dans entete"),
                2 if b < 1 << 20 => {}
                2 => return Err("BAR sous 1 Mio hors plage"),
                _ => return Err("type memoire BAR reserve 11"),
            }
            // Un BAR typé à base nulle reste visible dans la vue.
            // Sa seule issue admissible passe par le titre de ce démarrage.
            if b == 0 && v.commande & 2 != 0 {
                return Err("BAR sans base | MSE actif");
            }
            if b == 0 && !adresse.is_some_and(|a| v.i2c(a) && off==16 && lo==4) {
                return Err("BAR sans base | decodeurs non etablis");
            }
            v.spans[j] = Some((off as u8, b, None));
            if lo & 6 == 4 {
                j += 1;
            }
        }
        // Zéro ne prouve ni présence ni taille. Un titre EFI restant
        // sur ce registre sera refusé par rapprocher().
        j += 1;
    }
    detail.set(None);
    if pont {
        if v.classe >> 8 != 0x060400 {
            return Err("pont non positif");
        }
        let mot_bus=l(24);
        noter(24,mot_bus);
        let bus = mot_bus.to_le_bytes();
        v.pont = Some((bus[0], bus[1], bus[2]));
        for i in 0..2 {
            let off = 32 + i * 4;
            let w = l(off);
            noter(off,w);
            v.bruts[4 + i] = w;
            v.decrire(detail, off, None);
            let format = w & 15;
            if format != (w >> 16) & 15 || format > i as u32 {
                return Err("format fenetre PCI");
            }
            let mut b = u64::from(w & 0xfff0) << 16;
            let mut haut = u64::from(w & 0xfff00000) | 0xfffff;
            if format == 1 {
                v.bruts[6] = l(40);
                v.bruts[7] = l(44);
                noter(40,v.bruts[6]);noter(44,v.bruts[7]);
                b |= u64::from(v.bruts[6]) << 32;
                haut |= u64::from(v.bruts[7]) << 32;
                v.decrire(detail, off, None)
            }
            if b <= haut {
                v.spans[2 + i] = Some((
                    off as u8,
                    b,
                    Some((haut - b).checked_add(1).ok_or("fin fenetre PCI")?),
                ));
            }
        }
    }
    detail.set(None);
    let mut pos = if etat & (1 << 20) != 0 {
        let pointeur=l(52);
        noter(52,pointeur);
        (pointeur & 255) as usize
    } else {
        0
    };
    if v.sans_base() {v.decrire(detail,16,None);}
    if v.sans_base() && pos!=0x80 {
        return Err("chaine PM Serial IO non etablie");
    }
    let mut vus = 0u64;
    let mut etendu = false;
    let mut express = None;
    while pos != 0 {
        if !(64..=252).contains(&pos) || pos % 4 != 0 || vus & (1 << (pos / 4)) != 0 {
            return Err("chaine PCI invalide");
        }
        vus |= 1 << (pos / 4);
        let c = l(pos);
        if v.sans_base() {
            if copie(pos)!=u32::MAX && copie(pos)!=c {
                return Err("chaine Serial IO instable");
            }
            v.veille_i2c(pos,c,|o|{let x=l(o);noter(o,x);x})?;
        }
        noter(pos, c);
        let ctrl = (c >> 16) as u16;
        match c & 255 {
            0x05 => v.irq_ambigu |= v.msi.replace(ctrl).is_some(),
            0x11 => v.irq_ambigu |= v.msix.replace(ctrl).is_some(),
            0x10 => {
                // ARI change la signification des trois bits de fonction.
                // Refuser une route aval ARI avant de parcourir ses enfants.
                if pont && matches!((ctrl >> 4) & 15, 4 | 6) && ctrl & 15 >= 2 {
                    if pos + 0x28 > 252 {
                        return Err("controle ARI hors page");
                    }
                    let ctrl2 = l(pos + 0x28);
                    noter(pos + 0x28, ctrl2);
                    if ctrl2 & 32 != 0 {
                        return Err("routage ARI non qualifie");
                    }
                }
                if express.replace((pos,ctrl)).is_some() { return Err("PCI Express duplique"); }
                v.express=Some(ctrl);
                v.pcie = true;
                etendu = true
            }
            7 => etendu = true,
            0x14 => return Err("Enhanced Allocation non attribuee"),
            255 => return Err("ressource PCI etendue inconnue"),
            _ => {}
        }
        pos = ((c >> 8) & 255) as usize;
    }
    if v.sans_base() {detail.set(None);}
    if convention_seule {return Ok(Some(v));}
    if etendu {
        let mut pos = 256;
        let mut occupes = [0; 16];
        let mut entetes = [0u64; 16];
        let mut separe=None;
        let mut index = sriov::Index::default();
        let mut trafic = canaux::Index::default();
        let lu = |p| {
            let x = l(p);
            noter(p, x);
            x
        };
        while pos != 0 {
            marquer(&mut occupes, pos, 1)?;
            entetes[pos / 256] |= 1u64 << (pos / 4 % 64);
            let precedent = copie(pos);
            let c = l(pos);
            noter(pos, c);
            // Ne pas suivre le nouveau lien avant de détecter le changement.
            if precedent != u32::MAX && precedent != c {
                return Err("configuration ECAM instable");
            }
            let structure = |p| {
                let ancien = copie(p);
                let x = lu(p);
                // Une nouvelle géométrie ne doit jamais conduire la
                // seconde passe vers des mots non observés à la première.
                if precedent != u32::MAX && ancien != x {u32::MAX} else {x}
            };
            let id = c & 65535;
            let version = (c >> 16) & 15;
            // Après une VSEC opaque, seulement des formats standard bornables
            // ou une autre enveloppe. Aucun lecteur de pointeur, VF ou DVSEC.
            if v.opaque.is_some() && !matches!(id,1|3|4|6|0xb|0x18|0x19|0x1e|0x1f) {
                return Err("VSEC | suite non prouvee");
            }
            if id == 65535 || (id != 0 && version == 0) {
                return Err("entete etendue PCIe illisible");
            }
            // Réserver aussi le lien immédiat avant toute lecture de corps,
            // même dans une chaîne non monotone. Le libérer pour sa visite.
            let suivant = (c >> 20) as usize;
            if suivant != 0 {marquer(&mut occupes,suivant,1)?;}
            // Liste positive. Une version inconnue ne reçoit pas les
            // propriétés de la version précédente. Les indices d'isolation
            // ne valent ni preuve d'absence de DMA, ni titre pour une page.
            if extensions::versions(id as u16) & (1u16<<version)==0 {
                return Err(match id {
                    0x35 => "Streamlined VC | format distinct non qualifie",
                    0x10 | 0x24 => "version SR-IOV ou VF ReBAR inconnue",
                    0xb | 0x23 => "version etendue VSEC/DVSEC inconnue",
                    0x2b => "Alternate Protocol 002b | route non prouvee",
                    0x11 => "MR-IOV | attribution multiple inconnue",
                    0x12 => "Multicast | redirection non bornee",
                    0x1a => "multiplexage PCIe non attribue",
                    _ => "capacite ou version PCIe non attribuee",
                });
            }
            if suivant != 0 && suivant < pos {
                v.retour.get_or_insert((pos as u16, suivant as u16));
            }
            // Ne jamais lire le numéro de série. ACS, ATS, PRI et PASID
            // ne donnent aucun droit ici. Une collision structurelle peut
            // cependant masquer un décodeur.
            match id {
                2 | 8 | 9 => {
                    if express.is_none() {return Err("VC | port PCIe absent")}
                    trafic.ajouter(&mut occupes,pos,c,&structure,&mut v.canaux)?;
                }
                0x10 | 0x24 => index.ajouter(&mut occupes, pos, c, &lu)?,
                0xb | 0x23 => {
                    let hors_lien=limite.is_some_and(|p|p.couvre(adresse,&v));
                    if let Some(m)=constructeur::Releve::indexer(
                        &v, adresse, &mut occupes, pos, c, &lu, fabricant, hors_lien,
                    )? {
                        v.opaque.get_or_insert(m);
                    }
                }
                0x1d => {
                    let borne = extensions::dpc(&mut occupes,&v,pos,c,express,&structure,dpc);
                    if let Some(r)=dpc.get().filter(|r|usize::from(r.pos)==pos) {
                        let (port,flags)=express.ok_or("DPC | port perdu")?;
                        if copie(port)>>16!=u32::from(flags) || l(port)!=copie(port)
                            || l(pos)!=c || l(pos+4)!=r.brut {
                            return Err("DPC | lecture instable");
                        }
                    }
                    borne?;
                }
                1|3|4|6|7|0x16|0x17|0x19|0x1e|0x1f|0x22|0x25..=0x27|0x2a =>
                    extensions::borner(&mut occupes,pos,id,version,express,&structure)?,
                5 => {
                    if v.declaration.is_some() {return Err("RCLD | doublon")}
                    let n=extensions::liens(&mut occupes,pos,&structure)?;
                    v.declaration=Some((pos as u16,n));
                }
                13 => {
                    marquer(&mut occupes, pos + 4, 1)?;
                    let x = l(pos + 4);
                    if x & 0xffff == 0xffff {
                        return Err("geometrie ACS inconnue");
                    }
                    noter(pos + 4, x);
                    if acs_separe(v.ident) {
                        let (port,flags)=express.ok_or("ACS Intel | PCIe absent")?;
                        if !pont || flags>>4 & 15 !=4 || !matches!(flags&15,1|2)
                            || joindre_acs(x,0).is_none() || separe.replace((pos,c,port,x)).is_some() {
                            return Err("ACS Intel | profil non prouve");
                        }
                        marquer(&mut occupes,pos+8,1)?;
                    }
                    if x & 32 != 0 {
                        let n = if (x>>8)&255 == 0 { 256 } else { (x>>8)&255 };
                        marquer(&mut occupes, pos + 8, (n as usize).div_ceil(32))?;
                    }
                }
                14 | 15 | 24 | 27 => marquer(&mut occupes, pos + 4, 1)?,
                19 => marquer(&mut occupes, pos + 4, 3)?,
                0 | 0x15 => (),
                _ => return Err("analyse PCIe absente"),
            }
            if c & 65535 == 0x15 {
                // ReBAR v1. Lire la taille courante sans écrire le contrôle.
                marquer(&mut occupes, pos + 4, 2)?;
                if (c >> 16) & 15 != 1 || v.redimension.iter().any(Option::is_some) {
                    return Err("ReBAR ambigu");
                }
                let n = ((l(pos + 8) >> 5) & 7) as usize;
                if n == 0 || n > nb {
                    return Err("taille ReBAR");
                }
                if n > 1 {
                    marquer(&mut occupes, pos + 12, 2 * (n - 1))?;
                }
                for i in 0..n {
                    let cap = l(pos + 4 + i * 8);
                    let ctrl = l(pos + 8 + i * 8);
                    if i == 0 && ((ctrl >> 5) & 7) as usize != n {
                        return Err("compte ReBAR instable");
                    }
                    let bar = (ctrl & 7) as usize;
                    if bar < nb {
                        let precedent = v.rebar[bar].replace((pos + 8 + i * 8, cap, ctrl));
                        v.decrire(detail, 16 + 4 * bar, None);
                        if precedent.is_some() {
                            return Err("ReBAR duplique");
                        }
                    } else {
                        detail.set(Some(Detail {
                            ident: v.ident,
                            entete: v.entete,
                            commande: v.commande,
                            offset: pos + 8 + i * 8,
                            bas: ctrl,
                            haut: None,
                            efi: None,
                            limites: None,
                            rebar: Some((pos + 8 + i * 8, cap, ctrl)),
                        }));
                    }
                    let taille = (ctrl >> 8) & 63;
                    if bar >= nb
                        || taille >= 28
                        || cap & (16u32 << taille) == 0
                        || !v
                            .spans
                            .iter()
                            .flatten()
                            .any(|&(reg, _, len)| reg as usize == 16 + 4 * bar && len.is_none())
                        || v.redimension[bar].replace(1u64 << (20 + taille)).is_some()
                    {
                        return Err("taille ou registre ReBAR non corrobore");
                    }
                    detail.set(None);
                }
            }
            if suivant!=0 {occupes[suivant/256]&=!(1u64<<(suivant/4%64));}
            pos = suivant;
        }
        if v.canaux[1].is_some() && (v.entete & 128 == 0 || adresse.is_some_and(|a|a.2&7!=0)
            || v.canaux[0].is_some_and(|r|r.entete as u16==2)) {
            return Err("MFVC | fonction ou variante incompatible");
        }
        // Avant de lire les phases, vérifier de nouveau la description
        // complète. La seconde passe compare aussi les contenus des tables.
        for r in v.canaux.iter().flatten() {
            let p=r.pos as usize;
            let fin=p+16+12*(1+(r.port[0]&7) as usize);
            if (p..fin).step_by(4).any(|o|l(o)!=copie(o)) {
                return Err("VC | description instable avant table");
            }
        }
        trafic.terminer(&lu,&mut v.canaux)?;
        if v.opaque.is_none() {constructeur::Releve::completer(&lu, fabricant)?;}
        vf.set(index.lire(&lu)?);
        // Le lecteur descriptif ACS/ATS/PRI/PASID ne doit pas repartir
        // d'un chaînage matériel différent vers un corps opaque. Rejouer
        // les seuls en-têtes vérifiés de ce passage. Seuls les contrôles
        // déjà délimités restent à échantillonner pour l'isolation.
        let tete = |p:usize| p<4096 && p%4==0 && entetes[p/256] & (1u64<<(p/4%64))!=0;
        // Après vérification de toute la géométrie, y compris les liens
        // rétrogrades. Garder les deux mots bruts dans la collecte.
        let normalise=if let Some((pos,c,port,x))=separe {
            let stable=|| l(0)==v.ident && l(port)==copie(port) && l(pos)==c && l(pos+4)==x;
            if !stable(){return Err("ACS Intel | entete instable")}
            let ctl=lu(pos+8);
            if lu(pos+8)!=ctl || !stable(){return Err("ACS Intel | controle instable")}
            Some((pos+4,joindre_acs(x,ctl).ok_or("ACS Intel | bits inconnus")?))
        } else {None};
        v.isolation = capacites::lire(&|p| {
            if let Some((o,x))=normalise {if p==o {return Some(x)}}
            if tete(p) { Some(copie(p)) }
            else if p>=260 && tete(p-4) && matches!(copie(p-4) as u16,13|15|19|27) {
                Some(l(p))
            } else { None }
        }).ok();
    }
    Ok(Some(v))
}

pub fn observer(l: impl Fn(usize) -> u32) -> R<Option<Vue>> {
    observer_liens(l, |_, _| {})
}

pub fn observer_liens(l: impl Fn(usize) -> u32, trace: impl Fn(usize, u32)) -> R<Option<Vue>> {
    observer_detail(l, trace, None, &Cell::new(None))
}

pub fn observer_detail(
    l: impl Fn(usize) -> u32,
    trace: impl Fn(usize, u32),
    attendu: Option<Option<&Fonction>>,
    detail: &Cell<Option<Detail>>,
) -> R<Option<Vue>> {
    observer_attribue(l, trace, attendu, detail, None, &Cell::new(None))
}

pub fn observer_attribue(
    l: impl Fn(usize) -> u32,
    trace: impl Fn(usize, u32),
    attendu: Option<Option<&Fonction>>,
    detail: &Cell<Option<Detail>>,
    origine: Option<(Adresse, Registre<'_>)>,
    vf: &Cell<Option<sriov::Releve>>,
) -> R<Option<Vue>> {
    observer_profils(l, trace, attendu, detail, origine, vf, &Cell::new(None))
}

pub fn observer_profils(
    l: impl Fn(usize) -> u32,
    trace: impl Fn(usize, u32),
    attendu: Option<Option<&Fonction>>,
    detail: &Cell<Option<Detail>>,
    origine: Option<(Adresse, Registre<'_>)>,
    vf: &Cell<Option<sriov::Releve>>,
    fabricant: &Cell<Option<constructeur::Releve>>,
) -> R<Option<Vue>> {
    observer_dpc(l,trace,attendu,detail,origine,vf,fabricant,&Cell::new(None))
}

pub fn observer_dpc(
    l: impl Fn(usize) -> u32,
    trace: impl Fn(usize, u32),
    attendu: Option<Option<&Fonction>>,
    detail: &Cell<Option<Detail>>,
    origine: Option<(Adresse, Registre<'_>)>,
    vf: &Cell<Option<sriov::Releve>>,
    fabricant: &Cell<Option<constructeur::Releve>>,
    dpc: &Cell<Option<extensions::Dpc>>,
) -> R<Option<Vue>> {
    observer_cpu(l,trace,attendu,detail,origine,vf,fabricant,dpc,None)
}

// Chemin du seul inventaire natif. Une Vue opaque doit rester un veto
// explicite, même lorsque la topologie permet les lectures locales au CPU.
pub(crate) fn observer_cpu(
    l: impl Fn(usize) -> u32,
    trace: impl Fn(usize, u32),
    attendu: Option<Option<&Fonction>>,
    detail: &Cell<Option<Detail>>,
    origine: Option<(Adresse, Registre<'_>)>,
    vf: &Cell<Option<sriov::Releve>>,
    fabricant: &Cell<Option<constructeur::Releve>>,
    dpc: &Cell<Option<extensions::Dpc>>,
    limite:Option<lecture_cpu::Frontiere>,
) -> R<Option<Vue>> {
    // Comparer également tous les liens, même lorsque les deux listes
    // projetteraient les mêmes BAR. Aucun balayage des données opaques.
    use core::cell::Cell;
    let liens = [const { Cell::new(u32::MAX) }; 1024];
    let change = Cell::new(false);
    // Sur le lien projeté, figer aussi les mots non consignés par les
    // anciens lecteurs. Un nouvel offset en seconde passe est refusé
    // AVANT la lecture physique, même si le nouveau lien semble valide.
    let seconde=Cell::new(false);
    let vue = || {
        // Veto indépendant de la position dans la chaîne, y compris pour
        // un lien rétrograde ou une table annoncée avant sa cible opaque.
        let ident = Cell::new(0);
        let veto = Cell::new(false);
        let resultat = lire_une(false,limite,
            &|p| {
                if veto.get() || extensions::interdit(ident.get(),p) {
                    veto.set(true);
                    return u32::MAX;
                }
                if limite.is_some() && (p>4092 || p%4!=0 ||
                    (seconde.get() && liens[p/4].get()==u32::MAX)) {
                    veto.set(true);
                    return u32::MAX;
                }
                let x=l(p);
                if limite.is_some() {
                    let ancien=liens[p/4].get();
                    if x==u32::MAX || (ancien!=u32::MAX && ancien!=x) {
                        veto.set(true);
                        return u32::MAX;
                    }
                    liens[p/4].set(x);
                }
                if p==0 {ident.set(x);}
                x
            },
            &|p, x| {
                if veto.get() {return;}
                trace(p, x);
                let ancien = liens[p / 4].replace(x);
                if ancien != u32::MAX && ancien != x {
                    change.set(true)
                }
            },
            &|p| liens[p / 4].get(),
            attendu,
            detail,
            vf,
            origine.map(|x| x.0),
            fabricant,
            dpc,
        );
        if veto.get() {return Err("PCIe | lecture interdite dans une zone opaque");}
        resultat.map_err(|e| {
            if let (Some((a,r)), Some(mut d))=(origine,detail.get()) {
                if (16..40).contains(&d.offset) {
                    d.efi=r.plages().find(|p|p.source!=0 && p.titulaire==a &&
                        usize::from(p.registre)==d.offset).map(|p|(p.bus,p.n));
                    detail.set(Some(d));
                }
            }
            e
        })
    };
    let mut a = vue()?;
    let va = vf.get();
    let fournisseur = fabricant.get();
    let confinement = dpc.get();
    seconde.set(true);
    let mut b = vue()?;
    if confinement != dpc.get() {return Err("DPC | changement entre lectures");}
    if fournisseur != fabricant.get() {
        return Err("VSEC/DVSEC instable");
    }
    if let (Some(x), Some(y)) = (&mut a, &mut b) {
        if x.isolation != y.isolation {
            x.isolation = None;
            y.isolation = None;
        }
    }
    if a != b || va != vf.get() || change.get() {
        if let (Some(x), Some(y)) = (a, b) {
            if let Some(i) =
                (0..8).find(|&i| x.bruts[i] != y.bruts[i] || (i < 6 && x.rebar[i] != y.rebar[i]))
            {
                let debut = if i >= 6 {
                    5
                } else if i > 0 && x.bruts[i - 1] & 7 == 4 && x.spans[i - 1].is_some() {
                    i - 1
                } else {
                    i
                };
                y.decrire(detail, 16 + 4 * debut, None);
            }
        }
        return Err("configuration ECAM instable");
    }
    if let Some(pf)=a.as_ref().filter(|v|v.sans_base()) {
        let (adresse,registre)=origine.ok_or("BAR sans base | registre absent")?;
        registre.rapprocher(adresse,pf,detail)?;
    }
    if let (Some(pf), Some(mut r)) = (&a, fabricant.get()) {
        if let Some((a, registre)) = origine { registre.rapprocher(a, pf, detail)?; }
        if pf.opaque.is_some() {
            if vf.get().is_some() || pf.declaration.is_some() || pf.irq_ambigu {
                return Err("VSEC | ressources supplementaires non exclues");
            }
            return Ok(a);
        }
        let verdict = r.verifier(pf, origine);
        fabricant.set(Some(r));
        verdict?;
    }
    if let (Some(pf), Some(mut r)) = (&a, vf.get()) {
        let verdict = r.verifier(pf, origine.map(|x| x.0), origine.map(|x| x.1));
        vf.set(Some(r));
        verdict?;
    }
    Ok(a)
}

#[derive(Default, Debug, PartialEq, Eq)]
pub struct Bilan {
    pub fonctions: usize,
    pub monofonctions: usize,
    pub ponts: usize,
    pub msi: usize,
    pub msix: usize,
    /// Indices descriptifs seulement. Ne pas utiliser pour armer une route.
    pub incertitudes: usize,
    pub retour: Option<(Adresse, u16, u16)>,
}

// Preuve négative uniquement. Même lecteur de BAR et de fenêtres,
// limité aux 256 premiers octets. Aucune Vue partielle ne sort ici.
// Une discordance de titre ne peut jamais servir de raccourci ECAM.
pub fn independance(f:&Fonction,r:Registre<'_>,l:impl Fn(usize)->u32)->R<()> {
    let a=(f.segment,f.bus,f.devfn);
    let controle=|| -> R<_> {
        let copie=[const {Cell::new(u32::MAX)};64];
        let lire=|o|if o<256 {l(o)} else {u32::MAX};
        let v=lire_une(true,None,&lire,&|p,x|copie[p/4].set(x),&|p|copie[p/4].get(),
            Some(Some(f)),&Cell::new(None),&Cell::new(None),Some(a),&Cell::new(None),&Cell::new(None))?
            .ok_or("fonction perdue apres refus")?;
        r.rapprocher(a,&v,&Cell::new(None))?;
        Ok((v,copie.map(Cell::into_inner)))
    };
    let a=controle()?;
    if a!=controle()? {return Err("titres instables apres refus");}
    Ok(())
}

// Un échec de contenu n'est jamais converti en Vue. Pour exclure
// sa branche, il faut encore établir sa forme conventionnelle. Un pont
// refusé interdit sa plage à la descente ET aux autres ponts frères.
pub enum Passage {
    Complet(Vue),
    Ecarte { entete:u8, pont:Option<(u8,u8,u8)>, motif:&'static str },
}

#[derive(Clone,Copy,PartialEq,Eq)]
pub struct Route {
    entete:u8,
    bus:Option<u32>,
}

impl Route {
    // Ne lire 18h comme route qu'après avoir vérifié le type 1, l'identité
    // et la classe contre la remise. Pas de consultation de corps étendu.
    pub fn lire(f:&Fonction,l:impl Fn(usize)->u32)->R<Self> {
        if l(0)!=f.ident || l(8)!=f.classe {return Err("identite de route ECAM");}
        let entete=(l(12)>>16) as u8;
        let bus=match (entete&127,f.pont) {
            (0,None)=>None,
            (1,Some((b,h))) if f.classe>>8==0x060400=>{
                let x=l(24);
                if x&0xffffff!=u32::from_le_bytes([f.bus,b,h,0]) || b<=f.bus || h<b {
                    return Err("route secondaire non prouvee");
                }
                Some(x)
            }
            _=>return Err("type de route ECAM"),
        };
        Ok(Self{entete,bus})
    }
    pub fn ecarter(self,motif:&'static str)->Passage {
        Passage::Ecarte{entete:self.entete,pont:self.bus.map(|x|{
            let [a,b,c,_]=x.to_le_bytes();(a,b,c)
        }),motif}
    }
}

// Une racine par route ECAM prouvée. Aucune liste de handles EFI dans
// l'énumérateur. L'appelant décide comment rapprocher les occupants.
pub fn decouvrir(
    racines: &[(u16, u8, u8)],
    mut lire: impl FnMut(Adresse) -> R<Option<Vue>>,
    visiter: impl FnMut(Adresse, &Vue) -> R<()>,
) -> R<Bilan> {
    enumerer(racines,|a| Ok(lire(a)?.map(Passage::Complet)),visiter)?
}

// Même règle pour le parcours strict et pour l'étiquetage d'un refus
// local avant de décider si la collecte peut continuer sur un autre BDF.
pub fn variante_vc(devfn:u8,v:&Vue,mf:&mut bool)->R<()> {
    if devfn&7==0 {*mf=v.canaux[1].is_some();}
    else if v.canaux[1].is_some() {return Err("MFVC | hors fonction zero");}
    if let Some(r)=v.canaux[0] {
        if (r.entete as u16==9)!=*mf {return Err("VC | variante incompatible avec MFVC");}
    }
    Ok(())
}

// L'erreur externe arrête le parcours (route ou retrait non prouvé).
// L'erreur interne est un veto définitif après visite des routes indépendantes.
fn enumerer(
    racines:&[(u16,u8,u8)],
    mut lire:impl FnMut(Adresse)->R<Option<Passage>>,
    mut visiter:impl FnMut(Adresse,&Vue)->R<()>,
)->R<R<Bilan>> {
    let mut premier=None;
    let mut file = Vec::new();
    if racines.is_empty() {
        return Err("racine ECAM absente");
    }
    file.try_reserve(racines.len())
        .map_err(|_| "memoire topologie")?;
    for &(s, b, h) in racines {
        if b > h || file.iter().any(|&(t, x, y, _)| s == t && b <= y && x <= h) {
            return Err("racines ECAM ambigues");
        }
        file.push((s, b, h,true));
    }
    let mut bilan = Bilan::default();
    let mut i = 0;
    while i < file.len() {
        let (segment, bus, max, ouvert) = file[i];
        i += 1;
        if !ouvert {continue;}
        let mut unique = false;
        let mut mf = false;
        for devfn in 0..=255 {
            if devfn & 7 == 0 {
                unique = false;
                mf = false;
            }
            if unique {
                continue;
            }
            let a = (segment, bus, devfn);
            let Some(passage) = lire(a)? else { continue };
            let (entete,pont,valide)=match &passage {
                Passage::Complet(v)=>(v.entete,v.pont,true),
                Passage::Ecarte{entete,pont,motif}=>{
                    premier.get_or_insert(*motif);
                    (*entete,*pont,false)
                }
            };
            if devfn & 7 == 0 && entete & 0x80 == 0 {
                // En adressage conventionnel la fonction zéro stable définit
                // le format du slot. Une autre fonction annoncée est un conflit.
                unique = true;
                bilan.monofonctions += 1;
            }
            if let Some((primaire, b, h)) = pont {
                if primaire != bus
                    || b <= bus
                    || h < b
                    || h > max
                    || file
                        .iter()
                        .any(|&(s, x, y, _)| s == segment && x > bus && x <= h && b <= y)
                {
                    return Err("route de pont ambigue");
                }
                file.try_reserve(1).map_err(|_| "memoire topologie")?;
                file.push((segment, b, h,valide));
                bilan.ponts += 1;
            }
            // Le bit multifonction a été relu. Les sœurs conventionnelles
            // restent observables, sans déduire MFVC de la fonction refusée.
            let Passage::Complet(v)=passage else {continue;};
            // L'adressage ARI aval est déjà refusé. Le choix de la
            // variante VC dépend de la fonction zéro du même périphérique.
            variante_vc(devfn,&v,&mut mf)?;
            if v.canaux.iter().flatten().any(|r|r.incertains!=0) {bilan.incertitudes+=1;}
            visiter(a, &v)?;
            if let Some((p, q)) = v.retour {
                bilan.retour.get_or_insert((a, p, q));
            }
            bilan.incertitudes +=
                usize::from(v.sans_base() || v.irq_ambigu || v.pcie && v.isolation.is_none_or(|i| i.opaque));
            bilan.fonctions += 1;
            bilan.msi += usize::from(v.msi.is_some());
            bilan.msix += usize::from(v.msix.is_some());
        }
    }
    Ok(premier.map_or(Ok(bilan),Err))
}

/// Les racines sont des preuves de topologie distinctes des plages MCFG.
/// Une plage ne crée jamais un bus racine, ni une autorisation de mapper.
pub fn explorer_plan(
    racines: &[(u16, u8, u8)],
    plan: &apertures::geometrie::Plan,
    registre: Registre<'_>,
    fs: &[Fonction],
    lire: impl FnMut(Adresse, u64) -> R<Option<Vue>>,
) -> R<Bilan> {
    explorer_plan_detail(racines, plan, registre, fs, lire, &Cell::new(None))
}

pub fn explorer_plan_detail(
    racines: &[(u16, u8, u8)],
    plan: &apertures::geometrie::Plan,
    registre: Registre<'_>,
    fs: &[Fonction],
    mut lire: impl FnMut(Adresse, u64) -> R<Option<Vue>>,
    detail: &Cell<Option<Detail>>,
) -> R<Bilan> {
    verifier_plan(racines,plan,fs)?;
    explorer_detail(
        racines,
        registre,
        fs,
        |a| {
            detail.set(None);
            lire(a, plan.page(a.0, a.1, a.2)?)
        },
        detail,
    )
}

fn verifier_plan(racines:&[(u16,u8,u8)],plan:&apertures::geometrie::Plan,fs:&[Fonction])->R<()> {
    if !plan.complet() {
        return Err("autre domaine sans decodeur ECAM prouve");
    }
    for &(seg, b, h) in racines {
        plan.page(seg, b, 0)?;
        if h > plan.couverture(seg).2 {
            return Err("borne de racine hors MCFG");
        }
    }
    for (i, f) in fs.iter().enumerate() {
        plan.page(f.segment, f.bus, f.devfn)?;
        if fs[..i]
            .iter()
            .any(|a| (a.segment, a.bus, a.devfn) == (f.segment, f.bus, f.devfn))
        {
            return Err("fonction PCI dupliquee");
        }
    }
    Ok(())
}

// Seul le producteur des mappings peut distinguer le refus local d'un
// échec de retrait. Un Passage écarté rend toujours le résultat global Err.
pub fn collecter_plan(
    racines:&[(u16,u8,u8)],plan:&apertures::geometrie::Plan,fs:&[Fonction],
    mut lire:impl FnMut(Adresse,u64)->R<Option<Passage>>,
)->R<R<Bilan>> {
    verifier_plan(racines,plan,fs)?;
    let bilan=enumerer(racines,|a|lire(a,plan.page(a.0,a.1,a.2)?),|_,_|Ok(()))?;
    if matches!(&bilan,Ok(b) if b.fonctions!=fs.len()) {return Err("population ECAM incomplete");}
    Ok(bilan)
}

pub fn explorer(
    racines: &[(u16, u8, u8)],
    registre: Registre<'_>,
    fs: &[Fonction],
    lire: impl FnMut(Adresse) -> R<Option<Vue>>,
) -> R<Bilan> {
    explorer_detail(racines, registre, fs, lire, &Cell::new(None))
}

fn explorer_detail(
    racines: &[(u16, u8, u8)],
    registre: Registre<'_>,
    fs: &[Fonction],
    lire: impl FnMut(Adresse) -> R<Option<Vue>>,
    detail: &Cell<Option<Detail>>,
) -> R<Bilan> {
    let mut divergences = 0;
    let mut bilan = decouvrir(racines, lire, |a, v| {
        divergences+=usize::from(corroborer(registre,fs,a,v,detail)?);
        Ok(())
    })?;
    bilan.incertitudes += divergences;
    if bilan.fonctions != fs.len() {
        return Err("population ECAM incomplete");
    }
    Ok(bilan)
}


pub fn corroborer(registre:Registre<'_>,fs:&[Fonction],a:Adresse,v:&Vue,
    detail:&Cell<Option<Detail>>)->R<bool> {
    let mut divergence=false;
    let f = fs
        .iter()
        .find(|f| (f.segment, f.bus, f.devfn) == a)
        .ok_or("fonction ECAM inattendue")?;
    if (v.ident, v.classe, v.pont) != (f.ident, f.classe, f.pont.map(|(b, h)| (a.1, b, h))) {
        return Err("identite ou pont ECAM modifie");
    }
    if a.2 & 7 == 0
        && v.entete & 128 == 0
        && fs.iter().any(|x| {
            x.segment == a.0 && x.bus == a.1 && x.devfn >> 3 == a.2 >> 3 && x.devfn & 7 != 0
        })
    {
        return Err("EFI annonce un voisin sur slot monofonction");
    }
    if let Some(o) = f.pcie.filter(|o| o.etat == 2) {
        if !v
            .isolation
            .is_some_and(|c| (c.acs, c.supports, c.actifs) == (o.acs, o.disponibles, o.actifs))
        {
            divergence = true;
        }
    }
    registre.rapprocher(a,v,detail)?;
    Ok(divergence)
}

impl Registre<'_> {
    /// Lecture Ethernet seulement. Le BAR doit être le seul consommateur,
    /// dans une unique fenêtre racine directe et, le cas échéant, l'unique
    /// fenêtre mémoire ordinaire du pont parent déjà corroboré.
    pub fn bar_ethernet(self, a: Adresse, amont: Option<Adresse>, base: u64) -> R<u64> {
        self.hierarchie_ethernet(a,amont,base).map(|(_,n)|n)
    }

    pub fn hierarchie_ethernet(self,a:Adresse,amont:Option<Adresse>,base:u64)->R<((u64,u64),u64)> {
        if (a.1 == 0) != amont.is_none() || a.0 != 0 || amont.is_some_and(|b| b.0 != 0 || b.1 != 0)
        {
            return Err("route BAR0 non directe");
        }
        let mut titres = self
            .plages()
            .filter(|e| e.titulaire == a && e.registre == 16 && e.source == 1);
        let b = titres.next().ok_or("BAR0 sans titre")?;
        if titres.next().is_some()
            || b.role != 1
            || b.cpu != base
            || base == 0
            || b.n < 4096
            || !b.n.is_power_of_two()
            || base % b.n != 0
        {
            return Err("titre BAR0 ambigu");
        }
        let z = base.checked_add(b.n).ok_or("fin BAR0")?;
        let (mut racine, mut pont) = (None, false);
        for e in self.plages() {
            if e.cpu != e.bus {
                return Err("translation PCI incertaine");
            }
            if !e.touche(base, z) {
                continue;
            }
            if e.source == 1 && e.titulaire == a && e.registre == 16 {
                continue;
            }
            if e.role != 4 || e.cpu > base || e.cpu + e.n < z {
                return Err("alias BAR0");
            }
            match e.source {
                0 if e.titulaire.0 == 0 && racine.is_none() => racine = Some((e.cpu,e.n)),
                4 if Some(e.titulaire) == amont && e.registre == 32 && !pont => pont = true,
                _ => return Err("producteur BAR0 ambigu"),
            }
        }
        if pont != amont.is_some() {
            return Err("route BAR0 incomplete");
        }
        Ok((racine.ok_or("route BAR0 incomplete")?,b.n))
    }
}
