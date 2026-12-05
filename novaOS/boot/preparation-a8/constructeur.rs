// SPDX-License-Identifier: MIT
//! Profils de configuration PCIe. Les seuls accès sont des lectures de
//! configuration sous la garde ECAM. Une cible MMIO reste une exclusion.
use super::{Adresse, R, Registre, Vue, marquer};
use core::cell::Cell;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Releve {
    pub pos: usize,
    pub fonction: u32,
    pub classe: u32,
    pub entete: u32,
    pub definition: Option<u32>,
    pub designe: Option<u16>,
    pub dev_idle: Option<[u32; 3]>,
    pub bar: Option<(u64, u64, u64)>, // bus, CPU, taille du titre complet
}

impl Releve {
    pub fn dvsec(self) -> bool {
        self.entete as u16 == 0x23
    }
    pub fn constructeur(self) -> Option<u16> {
        if self.dvsec() {
            self.definition.map(|x| x as u16)
        } else {
            Some(self.fonction as u16)
        }
    }
    pub fn id(self) -> Option<u16> {
        if self.dvsec() {
            self.designe
        } else {
            self.definition.map(|x| x as u16)
        }
    }

    // Intel 631119 (Device IDs), 631120 §§21.1.4, 21.1.42–46.
    // La position documentée est un contrôle du profil après parcours
    // des liens, jamais l'origine d'une lecture spéculative.
    fn cnvi(self, pf: &Vue, a: Option<Adresse>) -> bool {
        self.constructeur() == Some(0x8086)
            && self.id() == Some(0x10)
            && !self.dvsec()
            && self.fonction >> 16 == 0xa0f0
            && self.classe >> 8 == 0x028000
            && matches!(self.classe as u8, 0 | 0x10 | 0x20)
            && pf.pcie
            && pf.pont.is_none()
            && pf.entete & 127 == 0
            && matches!(a,Some((_,0,d)) if d==20*8+3)
            && self.pos == 0x164
    }

    // Réserver toute la longueur avant de lire le second identifiant
    // DVSEC. Aucun corps opaque, numéro de série ou pointeur n'est suivi.
    pub(super) fn indexer(
        pf: &Vue,
        a: Option<Adresse>,
        occ: &mut [u64; 16],
        pos: usize,
        h: u32,
        lire: &impl Fn(usize) -> u32,
        trace: &Cell<Option<Self>>,
        hors_lien: bool,
    ) -> R<Option<&'static str>> {
        let precedent = trace.get();
        let mut r = Self {
            pos,
            fonction: pf.ident,
            classe: pf.classe,
            entete: h,
            definition: None,
            designe: None,
            dev_idle: None,
            bar: None,
        };
        trace.set(Some(r));
        if (h >> 16) & 15 != 1 {
            return Err("version etendue VSEC/DVSEC inconnue");
        }
        marquer(occ, pos + 4, 1)?;
        let x = lire(pos + 4);
        r.definition = Some(x);
        trace.set(Some(r));
        let n = (x >> 20) as usize;
        // Pour DVSEC le dernier identifiant occupe deux octets du DW2.
        // Ce lecteur exige des blocs complets en mots de configuration.
        if x == u32::MAX || n < if r.dvsec() { 12 } else { 8 } || n % 4 != 0 || n > 4096 - pos {
            return Err("longueur VSEC/DVSEC invalide ou non supportee");
        }
        if n > 8 {
            marquer(occ, pos + 8, n / 4 - 2)?;
        }
        let suivant = (h >> 20) as usize;
        if (pos..pos + n).contains(&suivant) {
            return Err("lien dans VSEC/DVSEC");
        }
        if r.dvsec() {
            let id = lire(pos + 8) as u16;
            r.designe = Some(id);
            trace.set(Some(r));
            return Err(match (x as u16, id) {
                (0 | 0xffff, _) | (_, 0xffff) => "identite DVSEC invalide",
                (0x1e98, 0 | 7 | 8) => "DVSEC CXL | plages ou registres non attribues",
                (0x8086, _) => "DVSEC Intel | ressources non attribuees",
                _ => "DVSEC 0023 | decodeur constructeur inconnu",
            });
        }
        if !r.cnvi(pf, a) {
            // Sans frontière indépendante, arrêt sur place. Sinon conserver
            // le veto et parcourir uniquement la chaîne PCIe normalisée.
            // Le bitmap couvre déjà chaque DWORD du corps inaccessible.
            if lire(pos) != h || lire(pos+4) != x {
                return Err("VSEC | enveloppe instable");
            }
            let motif=if pf.ident==0x139b_10de && pf.classe as u8==0xa2 && x==0x0241_0001 {
                "VSEC NVIDIA | effets et ressources GM107 non prouves"
            } else {"VSEC 000b | profil constructeur inconnu"};
            if !hors_lien {return Err(motif);}
            if x as u16==0xffff || precedent.is_some() && pf.opaque.is_none() {
                return Err("VSEC | chaine mixte ou identifiant invalide");
            }
            return Ok(Some(motif));
        }
        if precedent.is_some() {
            return Err("profil DevIdle duplique");
        }
        if (x >> 16) & 15 != 0 || n != 20 {
            return Err("revision ou longueur DevIdle");
        }
        Ok(None)
    }

    // Le corps n'est accessible qu'après validation de toute la chaîne.
    // Le seul profil admis a un emplacement unique dans la fonction.
    pub(super) fn completer(lire: &impl Fn(usize) -> u32, trace: &Cell<Option<Self>>) -> R<()> {
        let Some(mut r) = trace.get() else {
            return Ok(());
        };
        let mots = core::array::from_fn(|i| lire(r.pos + 8 + 4 * i));
        r.dev_idle = Some(mots);
        trace.set(Some(r));
        let [ltr, ptr, latence] = mots;
        if mots.contains(&u32::MAX) {
            return Err("DevIdle illisible");
        }
        // SWLTR VALID câblé à zéro. Ignorer emplacement et BARNUM
        // non significatifs. Ne jamais tenter la mise à jour du LTR.
        if ltr & 1 != 0 || ltr & 0xffff0 != 0 {
            return Err("DevIdle SW LTR actif ou reserve");
        }
        if ptr & 1 == 0 || ptr & 0xffff0 != 0 {
            return Err("pointeur DevIdle invalide");
        }
        if ptr & 14 != 0 {
            return Err("DevIdle hors BAR0");
        }
        if (ptr >> 20) & 3 != 0 {
            return Err("offset DevIdle non aligne");
        }
        if latence >> 13 != 0 || !matches!(latence >> 10, 2 | 3) {
            return Err("latence DevIdle reservee");
        }
        Ok(())
    }

    pub(super) fn verifier(&mut self, pf: &Vue, origine: Option<(Adresse, Registre<'_>)>) -> R<()> {
        let (a, registre) = origine.ok_or("DevIdle sans titre PCI")?;
        let [_, ptr, _] = self.dev_idle.ok_or("DevIdle incomplet")?;
        let offset = u64::from(ptr >> 20);
        let mut titres = registre
            .plages()
            .filter(|p| p.titulaire == a && p.registre == 16);
        let t = titres.next().ok_or("titre BAR0 DevIdle absent")?;
        self.bar = Some((t.bus, t.cpu, t.n));
        let base = (u64::from(pf.bruts[1]) << 32) | u64::from(pf.bar0 & !15);
        if titres.next().is_some()
            || t.source != 1
            || t.role != 1
            || t.cpu != t.bus
            || t.n != 16384
            || pf.bar0 & 0x3fff != 4
            || base == 0
            || t.bus != base
            || t.cpu & 0x3fff != 0
            || offset.checked_add(4).is_none_or(|fin| fin > t.n)
            || t.cpu.checked_add(t.n).is_none()
            || base.checked_add(t.n).is_none()
        {
            return Err("titre BAR0 DevIdle non corrobore");
        }
        // Le rapprochement générique reste obligatoire pour toute la
        // fonction, ses voisins, les traductions et les exclusions CPU.
        Ok(())
    }
}
