// SPDX-License-Identifier: MIT
//! Attribution passive. Les tailles proviennent du relevé non destructif.
//! L'ECAM donne les occupants, les bases et la topologie après ExitBootServices.
use super::{Fonction, apertures, large};
use alloc::vec::Vec;
type R<T> = Result<T, &'static str>;
pub type Adresse = (u16, u8, u8);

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

    fn rapprocher(self, a: Adresse, v: &Vue) -> R<()> {
        let mut vus = 0;
        for (reg, base, longueur) in v.spans.iter().flatten().copied() {
            let e = self
                .plages()
                .find(|e| e.source != 0 && e.titulaire == a && e.registre == reg)
                .ok_or("decodeur vif sans borne")?;
            if e.bus != base
                || v.redimension[(reg as usize - 16) / 4].is_some_and(|taille| taille != e.n)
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
        if self
            .plages()
            .filter(|e| e.source != 0 && e.titulaire == a)
            .count()
            != vus
        {
            return Err("ressource PCI disparue");
        }
        Ok(())
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug, Default)]
pub struct Vue {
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
    pub isolation: Option<capacites::Inventaire>,
    pub retour: Option<(u16, u16)>,
    irq_ambigu: bool,
}
#[path = "ecam_passif.rs"]
pub mod capacites;

// Une page de configuration par fonction. Marquer aussi les corps dont
// nous utilisons la géométrie, indépendamment de l'ordre des liens.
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

fn lire_une(l: &impl Fn(usize) -> u32, noter: &impl Fn(usize, u32)) -> R<Option<Vue>> {
    let id = l(0);
    if id == u32::MAX {
        return Ok(None);
    }
    if matches!(id as u16, 0 | 0xffff | 1) {
        return Err("identite ECAM invalide");
    }
    let etat = l(4);
    let mut v = Vue {
        ident: id,
        classe: l(8),
        commande: etat as u16,
        bar0: l(16),
        ..Vue::default()
    };
    let type_entete = (l(12) >> 16) & 127;
    if type_entete > 1 || etat == u32::MAX || v.classe == u32::MAX {
        return Err("entete PCI opaque");
    }
    let pont = type_entete == 1;
    if l(if pont { 56 } else { 48 }) & 1 != 0 {
        return Err("ROM PCI active");
    }
    let nb = if pont { 2 } else { 6 };
    let mut j = 0;
    while j < nb {
        let off = 16 + j * 4;
        let lo = l(off);
        if lo == u32::MAX {
            return Err("BAR illisible");
        }
        if lo & 1 == 0 && lo != 0 {
            let mut b = u64::from(lo & !15);
            match lo & 6 {
                0 => {}
                4 if j + 1 < nb => {
                    b |= u64::from(l(off + 4)) << 32;
                    j += 1
                }
                2 if b < 1 << 20 => {}
                _ => return Err("type BAR ambigu"),
            }
            if b == 0 {
                return Err("BAR sans base");
            }
            v.spans[j] = Some((off as u8, b, None));
        }
        j += 1;
    }
    if pont {
        if v.classe >> 8 != 0x060400 {
            return Err("pont non positif");
        }
        let bus = l(24).to_le_bytes();
        v.pont = Some((bus[0], bus[1], bus[2]));
        for i in 0..2 {
            let off = 32 + i * 4;
            let w = l(off);
            let format = w & 15;
            if format != (w >> 16) & 15 || format > i as u32 {
                return Err("format fenetre PCI");
            }
            let mut b = u64::from(w & 0xfff0) << 16;
            let mut haut = u64::from(w & 0xfff00000) | 0xfffff;
            if format == 1 {
                b |= u64::from(l(40)) << 32;
                haut |= u64::from(l(44)) << 32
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
    let mut pos = if etat & (1 << 20) != 0 {
        (l(52) & 255) as usize
    } else {
        0
    };
    let mut vus = 0u64;
    let mut etendu = false;
    while pos != 0 {
        if !(64..=252).contains(&pos) || pos % 4 != 0 || vus & (1 << (pos / 4)) != 0 {
            return Err("chaine PCI invalide");
        }
        vus |= 1 << (pos / 4);
        let c = l(pos);
        noter(pos, c);
        let ctrl = (c >> 16) as u16;
        match c & 255 {
            0x05 => v.irq_ambigu |= v.msi.replace(ctrl).is_some(),
            0x11 => v.irq_ambigu |= v.msix.replace(ctrl).is_some(),
            0x10 => {
                v.pcie = true;
                etendu = true
            }
            7 => etendu = true,
            0x14 | 255 => return Err("ressource PCI etendue inconnue"),
            _ => {}
        }
        pos = ((c >> 8) & 255) as usize;
    }
    if etendu {
        let mut pos = 256;
        let mut occupes = [0; 16];
        while pos != 0 {
            marquer(&mut occupes, pos, 1)?;
            let c = l(pos);
            noter(pos, c);
            let id = c & 65535;
            if id == 65535 || (id != 0 && (c >> 16) & 15 == 0) || matches!(id, 0x10 | 0x24 | 0x2b) {
                return Err("decodeur PCIe non borne");
            }
            let suivant = (c >> 20) as usize;
            if suivant != 0 && suivant < pos {
                v.retour.get_or_insert((pos as u16, suivant as u16));
            }
            // Ne jamais lire le numéro de série. ACS, ATS, PRI et PASID
            // ne donnent aucun droit ici. Une collision structurelle peut
            // cependant masquer un décodeur.
            match id {
                3 => marquer(&mut occupes, pos + 4, 2)?,
                13 => {
                    marquer(&mut occupes, pos + 4, 1)?;
                    let x = l(pos + 4) & 0xffff;
                    if x == 0xffff {
                        return Err("geometrie ACS inconnue");
                    }
                    noter(pos + 4, x);
                    if x & 32 != 0 {
                        let n = if x >> 8 == 0 { 256 } else { x >> 8 };
                        marquer(&mut occupes, pos + 8, (n as usize).div_ceil(32))?;
                    }
                }
                15 | 27 => marquer(&mut occupes, pos + 4, 1)?,
                19 => marquer(&mut occupes, pos + 4, 3)?,
                _ => {}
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
                    let bar = (ctrl & 7) as usize;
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
                }
            }
            pos = suivant;
        }
        v.isolation = capacites::lire(&|p| Some(l(p))).ok();
    }
    Ok(Some(v))
}

pub fn observer(l: impl Fn(usize) -> u32) -> R<Option<Vue>> {
    observer_liens(l, |_, _| {})
}

pub fn observer_liens(l: impl Fn(usize) -> u32, trace: impl Fn(usize, u32)) -> R<Option<Vue>> {
    // Comparer également tous les liens, même lorsque les deux listes
    // projetteraient les mêmes BAR. Aucun balayage des données opaques.
    use core::cell::Cell;
    let liens = [const { Cell::new(u32::MAX) }; 1024];
    let change = Cell::new(false);
    let vue = || {
        lire_une(&l, &|p, x| {
            trace(p, x);
            let ancien = liens[p / 4].replace(x);
            if ancien != u32::MAX && ancien != x {
                change.set(true)
            }
        })
    };
    let mut a = vue()?;
    let mut b = vue()?;
    if let (Some(x), Some(y)) = (&mut a, &mut b) {
        if x.isolation != y.isolation {
            x.isolation = None;
            y.isolation = None;
        }
    }
    if a != b || change.get() {
        return Err("configuration ECAM instable");
    }
    Ok(a)
}

#[derive(Default, Debug, PartialEq, Eq)]
pub struct Bilan {
    pub fonctions: usize,
    pub ponts: usize,
    pub msi: usize,
    pub msix: usize,
    /// Indices descriptifs seulement. Ne pas utiliser pour armer une route.
    pub incertitudes: usize,
    pub retour: Option<(Adresse, u16, u16)>,
}

// Une racine par route ECAM prouvée. Aucune liste de handles EFI dans
// l'énumérateur. L'appelant décide comment rapprocher les occupants.
pub fn decouvrir(
    racines: &[(u16, u8, u8)],
    mut lire: impl FnMut(Adresse) -> R<Option<Vue>>,
    mut visiter: impl FnMut(Adresse, &Vue) -> R<()>,
) -> R<Bilan> {
    let mut file = Vec::new();
    if racines.is_empty() {
        return Err("racine ECAM absente");
    }
    file.try_reserve(racines.len())
        .map_err(|_| "memoire topologie")?;
    for &(s, b, h) in racines {
        if b > h || file.iter().any(|&(t, x, y)| s == t && b <= y && x <= h) {
            return Err("racines ECAM ambigues");
        }
        file.push((s, b, h));
    }
    let mut bilan = Bilan::default();
    let mut i = 0;
    while i < file.len() {
        let (segment, bus, max) = file[i];
        i += 1;
        for devfn in 0..=255 {
            let a = (segment, bus, devfn);
            let Some(v) = lire(a)? else { continue };
            if let Some((primaire, b, h)) = v.pont {
                if primaire != bus
                    || b <= bus
                    || h < b
                    || h > max
                    || file
                        .iter()
                        .any(|&(s, x, y)| s == segment && x > bus && x <= h && b <= y)
                {
                    return Err("route de pont ambigue");
                }
                file.try_reserve(1).map_err(|_| "memoire topologie")?;
                file.push((segment, b, h));
                bilan.ponts += 1;
            }
            visiter(a, &v)?;
            if let Some((p, q)) = v.retour {
                bilan.retour.get_or_insert((a, p, q));
            }
            bilan.incertitudes +=
                usize::from(v.irq_ambigu || v.pcie && v.isolation.is_none_or(|i| i.opaque));
            bilan.fonctions += 1;
            bilan.msi += usize::from(v.msi.is_some());
            bilan.msix += usize::from(v.msix.is_some());
        }
    }
    Ok(bilan)
}

/// Les racines sont des preuves de topologie distinctes des plages MCFG.
/// Une plage ne crée jamais un bus racine, ni une autorisation de mapper.
pub fn explorer_plan(
    racines: &[(u16, u8, u8)],
    plan: &apertures::geometrie::Plan,
    registre: Registre<'_>,
    fs: &[Fonction],
    mut lire: impl FnMut(Adresse, u64) -> R<Option<Vue>>,
) -> R<Bilan> {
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
    explorer(racines, registre, fs, |a| {
        lire(a, plan.page(a.0, a.1, a.2)?)
    })
}

pub fn explorer(
    racines: &[(u16, u8, u8)],
    registre: Registre<'_>,
    fs: &[Fonction],
    lire: impl FnMut(Adresse) -> R<Option<Vue>>,
) -> R<Bilan> {
    let mut divergences = 0;
    let mut bilan = decouvrir(racines, lire, |a, v| {
        let f = fs
            .iter()
            .find(|f| (f.segment, f.bus, f.devfn) == a)
            .ok_or("fonction ECAM inattendue")?;
        if (v.ident, v.classe, v.pont) != (f.ident, f.classe, f.pont.map(|(b, h)| (a.1, b, h))) {
            return Err("identite ou pont ECAM modifie");
        }
        if let Some(o) = f.pcie.filter(|o| o.etat == 2) {
            if !v
                .isolation
                .is_some_and(|c| (c.acs, c.supports, c.actifs) == (o.acs, o.disponibles, o.actifs))
            {
                divergences += 1;
            }
        }
        registre.rapprocher(a, v)
    })?;
    bilan.incertitudes += divergences;
    if bilan.fonctions != fs.len() {
        return Err("population ECAM incomplete");
    }
    Ok(bilan)
}
