// SPDX-License-Identifier: MIT
//! PCI Express Base, VC et MFVC. Les décalages des tables sont relatifs
//! à la capacité. Aucune entrée de trafic ne fournit une adresse CPU.
use super::{R, marquer};

#[derive(Clone, Copy, Debug, PartialEq, Eq, Default)]
pub struct Resume {
    pub pos: u16,
    pub entete: u32,
    pub port: [u32; 3],
    // Masques par ordinal de ressource, indépendants des VC ID négociés.
    pub actifs: u8,
    pub inactifs: u8,
    pub incertains: u8,
    pub tables: u8,
    pub lues: u8,
}
#[derive(Clone, Copy, Default)]
struct Table {
    base: usize,
    bits: usize,
    phases: usize,
    vc: bool,
}

// Au plus deux structures par fonction (MFVC et VC 0009), chacune
// avec une table globale et une par ressource (EVCC sur trois bits).
#[derive(Default)]
pub(super) struct Index {
    tables: [[Table; 9]; 2],
    ids: [u8; 2],
}
fn mot(lire: &impl Fn(usize) -> u32, p: usize) -> R<u32> {
    match lire(p) {
        u32::MAX => Err("VC | mot de structure illisible"),
        x => Ok(x),
    }
}
impl Table {
    fn borner(
        &mut self,
        pris: &mut [u64; 16],
        r: &mut Resume,
        cap: u32,
        choix: usize,
        largeur: usize,
        globale: bool,
    ) -> R<()> {
        let modes = (cap & 255) as usize;
        let decalage = (cap >> 24) as usize;
        let admis = if globale { 0xf } else { 0x3f };
        // Un registre non applicable peut décrire zéro mode, sélection zéro.
        if modes & !admis != 0 || (modes != 0 || choix != 0) && modes & (1 << choix) == 0 {
            return Err("VC | arbitrage inconnu ou non annonce");
        }
        let phases = [0, 32, 64, 128, 128, 256];
        let max = (0..phases.len())
            .filter(|i| modes & (1 << i) != 0)
            .map(|i| phases[i])
            .max()
            .unwrap_or(0);
        if (max == 0) != (decalage == 0) {
            return Err("VC | presence de table contradictoire");
        }
        if max == 0 {
            return Ok(());
        }
        // L'unité d'offset vaut 16 octets, même si la capacité elle-même
        // n'est alignée que sur 4. Réserver le plus grand mode annoncé.
        self.base = r.pos as usize + 16 * decalage;
        self.bits = largeur;
        self.phases = phases[choix];
        self.vc = globale;
        marquer(pris, self.base, (max * largeur).div_ceil(32))?;
        r.tables += 1;
        Ok(())
    }
}

impl Index {
    pub(super) fn ajouter(
        &mut self,
        pris: &mut [u64; 16],
        p: usize,
        h: u32,
        lire: &impl Fn(usize) -> u32,
        vues: &mut [Option<Resume>; 2],
    ) -> R<()> {
        let mf = h as u16 == 8;
        let i = usize::from(mf);
        if vues[i].is_some() {
            return Err("VC | structure dupliquee");
        }
        marquer(pris, p + 4, 3)?;
        let a = mot(lire, p + 4)?;
        if a & 0x300 != 0 {
            return Err("VC | horloge reservee");
        }
        let n = (a & 7) as usize + 1;
        let bas = (a >> 4) & 7;
        if bas >= n as u32 {
            return Err("VC | nombre basse priorite");
        }
        marquer(pris, p + 16, 3 * n)?;
        let b = mot(lire, p + 8)?;
        let c = mot(lire, p + 12)?;
        let mut r = Resume {
            pos: p as u16,
            entete: h,
            port: [a, b, c],
            ..Resume::default()
        };
        if c & 1 != 0 || c >> 16 & !1 != 0 {
            return Err("VC | controle ou statut du port");
        }
        let choix = ((c >> 1) & 7) as usize;
        if bas == 0 && (b & 0xff00_00fe != 0 || choix != 0) {
            return Err("VC | table sans groupe basse priorite");
        }
        self.tables[i][0].borner(pris, &mut r, b, choix, 4, true)?;
        let mut tc = 0u8;
        let mut ids_actifs = 0u8;
        for j in 0..n {
            let off = p + 16 + j * 12;
            let cap = mot(lire, off)?;
            let ctrl = mot(lire, off + 4)?;
            let etat = mot(lire, off + 8)? >> 16;
            if ctrl & (1 << 16) != 0 || etat & !3 != 0 {
                return Err("VC | controle ou statut de ressource");
            }
            let mode = ((ctrl >> 17) & 7) as usize;
            self.tables[i][1 + j].borner(pris, &mut r, cap, mode, 1 << ((a >> 10) & 3), false)?;
            let id = ((ctrl >> 24) & 7) as u8;
            let actif = ctrl >> 31 != 0;
            let classes = ctrl as u8;
            if j == 0 && (!actif || id != 0 || classes & 1 == 0) {
                return Err("VC | canal par defaut incoherent");
            }
            if actif {
                if ids_actifs & (1 << id) != 0 || tc & classes != 0 {
                    return Err("VC | identifiant ou classe active dupliquee");
                }
                if j <= bas as usize {
                    self.ids[i] |= 1 << id;
                }
                ids_actifs |= 1 << id;
                tc |= classes;
            }
            if etat != 0 || (j <= bas as usize && c & 0x10000 != 0) {
                r.incertains |= 1 << j;
            } else if actif {
                r.actifs |= 1 << j;
            } else {
                r.inactifs |= 1 << j;
            }
        }
        vues[i] = Some(r);
        Ok(())
    }

    // Les contenus ne sont lus qu'après avoir borné toute la chaîne.
    // Le choix courant fixe le nombre d'entrées interprétables. Les autres
    // restent réservées. Un numéro de port/fonction ne sera jamais suivi.
    pub(super) fn terminer(
        &self,
        lire: &impl Fn(usize) -> u32,
        vues: &mut [Option<Resume>; 2],
    ) -> R<()> {
        for (i, vue) in vues.iter_mut().enumerate() {
            let Some(r) = vue else { continue };
            for t in &self.tables[i] {
                if t.phases == 0 {
                    continue;
                }
                for k in 0..(t.phases * t.bits).div_ceil(32) {
                    let x = lire(t.base + 4 * k);
                    if x == u32::MAX {
                        return Err("VC | table illisible");
                    }
                    if t.vc {
                        for shift in (0..32).step_by(4) {
                            let id = (x >> shift) & 15;
                            if id > 7 || self.ids[i] & (1 << id) == 0 {
                                return Err("VC | phase hors groupe actif");
                            }
                        }
                    }
                }
                r.lues += 1;
            }
        }
        Ok(())
    }
}
