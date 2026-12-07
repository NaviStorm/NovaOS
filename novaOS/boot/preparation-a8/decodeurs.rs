// SPDX-License-Identifier: MIT
//! Profils de registres du pont hôte. Aucun accès matériel dans ce module.
use super::apertures::vtd_decode;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Famille {
    Q35,
    Skylake,
    TigerLake,
}

pub fn famille(ident: u32, classe_revision: u32) -> Result<Famille, &'static str> {
    if classe_revision >> 8 != 0x060000 || classe_revision as u8 == 0xff {
        return Err("identite ou revision du pont inconnue");
    }
    match (ident, classe_revision as u8) {
        (0x29c08086, 0x00) => Ok(Famille::Q35),
        (0x19108086, 0x07) => Ok(Famille::Skylake),
        (0x9a148086, 0x01) => Ok(Famille::TigerLake),
        _ => Err("famille de decodeurs inconnue"),
    }
}

// Ordre des deux registres communs puis IPU et quatre moteurs iTBT. Ces
// sept emplacements décrivent les registres du silicium, pas un quota système.
const TIGER: &[usize] = &[0x5400, 0x5410, 0x7880, 0x7888, 0x7890, 0x7898, 0x78a0];
impl Famille {
    /// Étendue conservatrice exclue des adresses candidates (coreboot iomap.h).
    pub fn etendue_mch(self) -> u64 {
        match self {
            Self::Q35 => 0,
            Self::Skylake => 0x8000,
            Self::TigerLake => 0x20000,
        }
    }

    pub fn mch(self, reg: u64) -> Option<u64> {
        let alignement = match self {
            Self::Q35 => return None,
            Self::Skylake => 0x8000,
            Self::TigerLake => 0x10000,
        };
        let base = reg & !1;
        (reg & 1 != 0
            && base != 0
            && base % alignement == 0
            && base.checked_add(self.etendue_mch())? <= 1 << 39)
            .then_some(base)
    }

    pub fn offsets(self) -> &'static [usize] {
        match self {
            Self::Q35 => &[],
            Self::Skylake => &TIGER[..2],
            Self::TigerLake => TIGER,
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Portee {
    Graphique,
    Defaut,
    Ipu,
    Thunderbolt(u8),
    Autre,
}

/// Une portée explicite doit désigner exactement une fonction du bus racine.
/// Le résolveur multi-DRHD valide séparément la topologie PCI complète.
pub fn portee(defaut: bool, directe: Option<(u8, u8, u8)>) -> Portee {
    if defaut {
        return Portee::Defaut;
    }
    match directe {
        Some((1, 2, 0)) => Portee::Graphique,
        Some((1, 5, 0)) => Portee::Ipu,
        Some((2, 7, f @ 0..=3)) => Portee::Thunderbolt(f),
        _ => Portee::Autre,
    }
}

pub fn disponible(a: u32, b: u32) -> Result<(), &'static str> {
    if a != b || a == u32::MAX {
        return Err("CAPID0_A instable ou illisible");
    }
    if a & (1 << 23) != 0 {
        return Err("VT-d desactive par CAPID0_A");
    }
    Ok(())
}

pub fn voisin(reg: u64) -> Result<Option<u64>, &'static str> {
    if reg & 1 == 0 {
        return Ok(None);
    }
    vtd_decode(reg).map(Some).ok_or("geometrie EPBAR/DMIBAR")
}

/// Sur les deux System Agents documentés, TOLUD[31:20] sépare
/// la DRAM basse de la fenêtre système. Cette borne ne donne aucun titre.
pub fn hors_dram_basse(tolud:u32,b:u64,n:u64)->Result<(),&'static str> {
    let plancher=u64::from(tolud&0xfff00000);
    if plancher==0 || tolud&0xffffe!=0 || b<plancher || n==0 ||
        !b.checked_add(n).is_some_and(|fin|fin<=1u64<<32) {
        return Err("hors fenetre systeme TOLUD..4G");
    }
    Ok(())
}

#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct Decodeurs {
    pages: [Option<u64>; 7],
    conflits: [bool; 7],
}

impl Decodeurs {
    pub fn lire(famille: Famille, a: &[u64], b: &[u64]) -> Result<Self, &'static str> {
        let d=Self::par_unite(famille,a,b)?;
        if d.conflits.contains(&true) {return Err("alias de deux decodeurs VT-d")}
        Ok(d)
    }

    pub fn par_unite(famille: Famille, a: &[u64], b: &[u64]) -> Result<Self, &'static str> {
        if a.len() != famille.offsets().len() || a != b {
            return Err("decodeurs VT-d incomplets ou instables");
        }
        let mut d = Self::default();
        for (i, &reg) in a.iter().enumerate() {
            if reg & 1 == 0 {
                continue;
            }
            let p = vtd_decode(reg).ok_or("geometrie VT BAR active invalide")?;
            for j in 0..i {
                if d.pages[j]==Some(p) {
                    d.conflits[i]=true;
                    d.conflits[j]=true;
                }
            }
            d.pages[i] = Some(p);
        }
        Ok(d)
    }

    /// Ces fenêtres du MCH ne sont jamais des preuves positives. Lorsque le
    /// décodage du bit actif est incertain, considérer toute base non nulle.
    pub fn exclure_voisin(
        &self,
        reg: u64,
        taille: u64,
        mch: (u64, u64),
    ) -> Result<(), &'static str> {
        let mut d=*self;
        d.borner_voisin(reg,taille,mch)?;
        if d.conflits.contains(&true) {return Err("alias du decodeur voisin")}
        Ok(())
    }

    pub fn borner_voisin(&mut self,reg:u64,taille:u64,mch:(u64,u64))->Result<(),&'static str> {
        if reg == 0 {
            return Ok(());
        }
        let base = reg & !1;
        let fin = base.checked_add(taille).ok_or("fin du decodeur voisin")?;
        if base == 0 || !taille.is_power_of_two() || base % taille != 0 || fin > 1 << 39 {
            return Err("geometrie du decodeur voisin inconnue");
        }
        let fin_mch = mch.0.checked_add(mch.1).ok_or("fin du MCHBAR")?;
        if base < fin_mch && mch.0 < fin {
            return Err("alias du decodeur voisin");
        }
        for (i,p) in self.pages.iter().enumerate() {
            self.conflits[i]|=p.is_some_and(|p|(base..fin).contains(&p));
        }
        Ok(())
    }

    pub fn contient(&self, page: u64) -> bool {
        self.pages.contains(&Some(page))
    }

    pub fn nombre(&self) -> usize {
        self.pages.iter().flatten().count()
    }

    pub fn source(&self, page: u64, portee: Portee) -> Result<&'static str, &'static str> {
        let i = self
            .pages
            .iter()
            .position(|p| *p == Some(page))
            .ok_or("decodeur VT-d independant absent")?;
        if self.conflits[i] {return Err("alias de decodeurs sur cette DRHD")}
        match (i, portee) {
            (0, Portee::Graphique) => Ok("GFXVTBAR Intel"),
            (1, Portee::Defaut) => Ok("VTVC0BAR Intel"),
            (2, Portee::Ipu) => Ok("IPUVTBAR Intel"),
            (3..=6, Portee::Thunderbolt(f)) if i == 3 + usize::from(f) => Ok("iTBT VTBAR Intel"),
            _ => Err("portee DMAR contraire au decodeur"),
        }
    }
}

/// Le décodeur matériel fournit l'identité. Le firmware doit aussi rendre
/// toute la page disponible pour des lectures CPU. Un trou n'est pas une ressource.
pub fn reservation(
    page: u64,
    efi_mmio: bool,
    r: super::apertures::Ressources<'_>,
) -> Result<(), &'static str> {
    let fin = page.checked_add(4096).ok_or("fin de page")?;
    if !r.pi_complet {
        return Err("inventaire PI incomplet");
    }
    let mut couvert = false;
    for (base, taille) in super::apertures::plages(r.plateforme) {
        let limite = base.checked_add(taille).ok_or("geometrie PI")?;
        if base < fin && page < limite {
            if couvert || base > page || limite < fin {
                return Err("couverture PI contradictoire");
            }
            couvert = true;
        }
    }
    if couvert || efi_mmio {
        Ok(())
    } else {
        Err("page sans reservation MMIO EFI/PI")
    }
}

/// Exclusions ACPI communes aux pages VT-d, chipset et configuration.
pub fn exclure_acpi(
    page: u64,
    controleurs: &[core::ops::Range<u64>],
    rmrr: impl Iterator<Item = (u64, u64)>,
) -> Result<(), &'static str> {
    let fin = page.checked_add(4096).ok_or("fin de page")?;
    if controleurs.iter().any(|e| page < e.end && e.start < fin) {
        return Err("registre HPET/APIC");
    }
    for (base, taille) in rmrr {
        let limite = base.checked_add(taille).ok_or("geometrie RMRR")?;
        if page < limite && base < fin {
            return Err("recouvrement RMRR");
        }
    }
    Ok(())
}
