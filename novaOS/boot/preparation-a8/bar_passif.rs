// SPDX-License-Identifier: MIT
//! Un titre EFI reste une exclusion pendant tout le démarrage.
//! Le décodage CPU, la permission de bus master et la propriété sont distincts.
use super::*;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Etat {
    NonImplemente,
    Indetermine,
    NonAssigne,
    AssigneInactif,
    DecodagePermis,
    Fixe,
    Port,
    Suite,
    HorsBar,
}

// Empreinte sans perte des champs nécessaires aux comparaisons entre inventaires.
// Les titres proviennent de la même annexe immuable. Ne jamais en tirer un bail.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Constat {
    pub adresse: Adresse,
    pub ident: u32,
    pub entete: u8,
    pub commande: u16,
    pub mots: [u32; 8],
    pub etats: [Etat; 6],
    pub pm: Option<u32>,
    pub veille: Option<[u32; 2]>,
    pub exclusion: Option<(u64, u64)>,
}

impl Vue {
    // Intel 631119-007 table des Device IDs et 631120-002 ch. 13.
    // Cohérence de la fonction PCI visible et de son instance de famille.
    // Ne couvre ni le mode caché ni les autres fonctions Serial IO.
    pub(super) fn i2c(&self, a: Adresse) -> bool {
        let (s, b, d) = a;
        let id = match (d >> 3, d & 7) {
            (21, f @ 0..=3) => 0xa0e8 + u32::from(f),
            (25, f @ 0..=1) => 0xa0c5 + u32::from(f),
            _ => return false,
        };
        s == 0
            && b == 0
            && self.ident == ((id << 16) | 0x8086)
            && self.classe >> 8 == 0x0c8000
            && matches!(self.classe as u8, 0 | 0x10 | 0x20)
            && self.entete & 127 == 0
    }

    pub(super) fn sans_base(&self) -> bool {
        self.spans
            .iter()
            .flatten()
            .any(|&(_, base, n)| base == 0 && n.is_none())
    }

    // Un zéro nu ne prouve pas l'absence. Les emplacements absents ne
    // sont nommés que pour la disposition explicitement documentée.
    pub fn constat(&self, a: Adresse, r: Registre<'_>) -> Constat {
        let mut c = Constat {
            adresse: a,
            ident: self.ident,
            entete: self.entete,
            commande: self.commande,
            mots: self.bruts,
            etats: [Etat::HorsBar; 6],
            pm: self.pm_i2c,
            veille: self.veille,
            exclusion: None,
        };
        let mut i = 0;
        let n = if self.entete & 127 == 1 { 2 } else { 6 };
        while i < n {
            let lo = self.bruts[i];
            let t = r
                .plages()
                .find(|p| p.titulaire == a && usize::from(p.registre) == 16 + i * 4);
            c.etats[i] = if lo == 0 {
                if self.i2c(a) && i >= 4 {
                    Etat::NonImplemente
                } else {
                    Etat::Indetermine
                }
            } else if lo & 1 != 0 {
                Etat::Port
            } else if t.is_some_and(|p| p.source == 5) {
                Etat::Fixe
            } else if self.spans[i].is_some_and(|(_, base, _)| base == 0) {
                c.exclusion = t.map(|p| (p.cpu, p.n));
                Etat::NonAssigne
            } else if self.commande & 2 == 0 {
                Etat::AssigneInactif
            } else {
                Etat::DecodagePermis
            };
            if lo & 7 == 4 && i + 1 < n {
                i += 1;
                c.etats[i] = Etat::Suite;
            }
            i += 1;
        }
        c
    }

    // PCI conventionnel 09, distinct de la VSEC PCIe CNVi. Ne lire que
    // les deux descripteurs documentés, jamais les commandes référencées.
    pub(super) fn veille_i2c(&mut self, pos: usize, c: u32, lu: impl Fn(usize) -> u32) -> R<()> {
        match (pos, c) {
            (0x80, h) if h & 255 == 1 && matches!((h >> 8) & 255, 0 | 0x90) => {
                self.pm_i2c = Some(h);
                Ok(())
            }
            (0x90, 0xf0140009) => {
                let m = [lu(0x98), lu(0x9c)];
                // §§13.1.15–16. Conserver les seules formes publiées
                // (offset de mot dans BAR0) avec validité 0 ou 1, ou un mot nul.
                if m.iter()
                    .zip([0x2101, 0x24c1])
                    .any(|(&v, attendu)| v != 0 && (v | 1) != attendu)
                {
                    return Err("pointeur Serial IO hors profil");
                }
                self.veille = Some(m);
                Ok(())
            }
            _ => Err("capacite Serial IO non attribuee"),
        }
    }
}

impl Registre<'_> {
    // Dérogation limitée à la poursuite de l'inventaire CPU passif.
    // Aucun octet du BAR à zéro (ni de l'ancien titre) ne devient lisible.
    pub(super) fn exclure_inactif(self, a: Adresse, v: &Vue, e: Plage) -> R<()> {
        if v.commande & 2 != 0 {
            return Err("BAR sans base | MSE actif");
        }
        if !v.i2c(a)
            || e.registre != 16
            || v.bruts[..2] != [4, 0]
            || v.bruts[4..6] != [0, 0]
            || v.redimension.iter().any(Option::is_some)
        {
            return Err("BAR sans base | decodeurs non etablis");
        }
        // BAR1 matériel optionnel (+18/+1c) : soit deux zéros sans
        // titre (présence indéterminée, MSE coupé), soit une seconde
        // fenêtre de 4 Kio exclue indépendamment par rapprochement.
        if v.bruts[2..4] != [0, 0] {
            let autre = self
                .plages()
                .find(|p| p.titulaire == a && p.registre == 24)
                .ok_or("BAR secondaire Serial IO non borne")?;
            if v.bruts[2] & 0xfff != 4
                || (u64::from(v.bruts[3]) << 32 | u64::from(v.bruts[2] & !15)) != autre.bus
            {
                return Err("BAR secondaire Serial IO incoherent");
            }
            self.exclusion_directe(a, autre)?;
        }
        self.exclusion_directe(a, e)
    }

    fn exclusion_directe(self, a: Adresse, e: Plage) -> R<()> {
        if e.source != 1 || e.role != 1 || e.cpu != e.bus || e.cpu == 0 || e.n != 4096 {
            return Err("ancien titre EFI non attribuable");
        }
        let fin = e.cpu.checked_add(e.n).ok_or("fin exclusion inactive")?;
        let mut racine = false;
        for p in self.plages() {
            if p.cpu != p.bus {
                return Err("translation racine non corroboree");
            }
            if !p.touche(e.cpu, fin) || (p.titulaire == a && p.registre == e.registre) {
                continue;
            }
            if p.source != 0
                || p.role != 4
                || p.titulaire.0 != a.0
                || racine
                || p.cpu > e.cpu
                || p.cpu + p.n < fin
            {
                return Err("collision ancienne exclusion PCI");
            }
            racine = true;
        }
        if !racine {
            return Err("ancienne exclusion hors racine prouvee");
        }
        Ok(())
    }
}
