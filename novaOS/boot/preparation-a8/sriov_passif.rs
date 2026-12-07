// SPDX-License-Identifier: MIT
//! Configuration PCIe en lecture seule. Aucune sonde de taille, aucune
//! consultation de VF, de table de migration ni de destination d'interruption.
use super::{Adresse, R, Registre, Vue, marquer};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Etat {
    Indetermine,
    Inactives,
    Actives,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct PlageVf {
    pub base: u64,
    pub large: bool,
    pub pas: Option<u64>,
    // Fin exclusive sur le bus, pour l'enveloppe TotalVFs. Jamais un titre CPU.
    pub fin: Option<u64>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Releve {
    pub pos: usize,
    pub mots: [u32; 16],
    pub rebar: [Option<(u32, u32)>; 6],
    pub plages: [Option<PlageVf>; 6],
    pub rid: Option<(u16, u16)>,
    pub etat: Etat,
}

#[derive(Default)]
pub(super) struct Index {
    pub pf: Option<usize>,
    pub tailles: Option<(usize, usize)>,
}

impl Index {
    // Réserver les corps avant de les interpréter, y compris lorsque le
    // successeur est situé plus bas. Ne jamais consommer un lien comme VF BAR.
    pub(super) fn ajouter(
        &mut self,
        occ: &mut [u64; 16],
        p: usize,
        h: u32,
        lire: &impl Fn(usize) -> u32,
    ) -> R<()> {
        if h >> 16 & 15 != 1 {
            return Err("version SR-IOV ou VF ReBAR inconnue");
        }
        if h as u16 == 0x10 {
            if self.pf.replace(p).is_some() {
                return Err("SR-IOV duplique");
            }
            return marquer(occ, p + 4, 15).map_err(|e| match e {
                "cycle ou chevauchement PCIe" => "SR-IOV | chevauchement PCIe",
                _ => "SR-IOV tronque ou superpose",
            });
        }
        marquer(occ, p + 4, 2)?;
        let n = ((lire(p + 8) >> 5) & 7) as usize;
        if !(1..=6).contains(&n) {
            return Err("compte VF ReBAR");
        }
        if n > 1 {
            marquer(occ, p + 12, 2 * (n - 1))?;
        }
        if self.tailles.replace((p, n)).is_some() {
            return Err("VF ReBAR duplique");
        }
        Ok(())
    }

    pub(super) fn lire(self, lire: &impl Fn(usize) -> u32) -> R<Option<Releve>> {
        let Some(pos) = self.pf else {
            return if self.tailles.is_some() {
                Err("VF ReBAR sans SR-IOV")
            } else {
                Ok(None)
            };
        };
        let mots = core::array::from_fn(|i| lire(pos + 4 * i));
        if mots[0] & 0xfffff != 0x10010 || mots.contains(&u32::MAX) {
            return Err("SR-IOV illisible ou entete changee");
        }
        let mut rebar = [None; 6];
        if let Some((p, n)) = self.tailles {
            for i in 0..n {
                let cap = lire(p + 4 + 8 * i);
                let ctrl = lire(p + 8 + 8 * i);
                let index = (ctrl & 7) as usize;
                if i == 0 && ((ctrl >> 5) & 7) as usize != n {
                    return Err("compte VF ReBAR instable");
                }
                if index >= 6 || rebar[index].replace((cap, ctrl)).is_some() {
                    return Err("index VF ReBAR invalide ou repete");
                }
            }
        }
        Ok(Some(Releve {
            pos,
            mots,
            rebar,
            plages: [None; 6],
            rid: None,
            etat: Etat::Indetermine,
        }))
    }
}

// Sous-ensemble v1 commun aux lecteurs historiques. Ne pas interpréter
// les encodages de tailles étendues sans contrat de version.
fn taille(cap: u32, ctrl: u32) -> R<u64> {
    let code = (ctrl >> 8) & 63;
    if cap & 15 != 0 || ctrl & 0xffff_c018 != 0 || code >= 28 || cap & (16 << code) == 0 {
        return Err("taille VF ReBAR non supportee");
    }
    Ok(1u64 << (20 + code))
}

impl Releve {
    pub(super) fn verifier(
        &mut self,
        pf: &Vue,
        adresse: Option<Adresse>,
        registre: Option<Registre<'_>>,
    ) -> R<()> {
        let m = self.mots;
        if !pf.pcie || pf.pont.is_some() {
            return Err("SR-IOV hors fonction PCIe terminale");
        }
        let ctrl = m[2] as u16;
        let initial = m[3] as u16;
        let total = (m[3] >> 16) as u16;
        let num = m[4] as u16;
        let premier = m[5] as u16;
        let pas = (m[5] >> 16) as u16;
        let actif = ctrl & 1 != 0;
        if m[2] & !0x1_003f != 0 || m[4] >> 24 != 0 || m[6] as u16 != 0 {
            return Err("bits SR-IOV non interpretes");
        }
        // Seuls les indicateurs de migration, de hiérarchie ARI, de
        // tags et le numéro de message sont compris. Aucun tag VF armé.
        if m[1] & !0xffe0_0007 != 0 || ctrl & 32 != 0 {
            return Err("capacites ou tags VF non qualifies");
        }
        if ctrl & 0x10 != 0 {
            return Err("hierarchie ARI VF non attribuee");
        }
        if ctrl & 6 != 0 || m[2] >> 16 != 0 || m[15] != 0 && m[1] & 1 == 0 {
            return Err("migration VF ou interruption ambigue");
        }
        if !actif && ctrl & 8 != 0 {
            return Err("VF MSE arme sans VF Enable");
        }
        if initial > total
            || num > total
            || (actif && num == 0)
            || (m[1] & 1 == 0 && initial != total)
        {
            return Err("effectifs SR-IOV incoherents");
        }
        if total > 0 && matches!(m[6] >> 16, 0 | 0xffff) {
            return Err("identite VF invalide");
        }
        if (total > 0 && m[7] == 0)
            || (m[8] != 0 && (!m[8].is_power_of_two() || m[8] & m[7] != m[8]))
            || (actif && m[8] == 0)
        {
            return Err("pages SR-IOV incoherentes");
        }
        // Offset et stride peuvent dépendre de NumVFs. Ne jamais fabriquer
        // d'identités pour les VF non demandées ni substituer TotalVFs à NumVFs.
        if num != 0 {
            if premier == 0 || (num > 1 && pas == 0) {
                return Err("alias RID VF");
            }
            let (_, bus, d) = adresse.ok_or("RID PF absent")?;
            let a = u16::from_be_bytes([bus, d])
                .checked_add(premier)
                .ok_or("premier RID VF hors segment")?;
            let b = (num - 1)
                .checked_mul(pas)
                .and_then(|x| a.checked_add(x))
                .ok_or("dernier RID VF hors segment")?;
            self.rid = Some((a, b));
        }
        let page = if m[8] == 0 {
            4096
        } else {
            4096 * u64::from(m[8])
        };
        let mut i = 0;
        let mut non_borne = false;
        while i < 6 {
            let bas = m[9 + i];
            if !matches!(bas & 7, 0 | 4) {
                return Err("type VF BAR reserve ou IO");
            }
            let large = bas & 4 != 0;
            let mut base = u64::from(bas & !15);
            if large {
                if i == 5 || self.rebar[i + 1].is_some() {
                    return Err("paire VF BAR64 invalide");
                }
                base |= u64::from(m[10 + i]) << 32;
            }
            let pas = self.rebar[i].map(|(c, x)| taille(c, x)).transpose()?;
            if base % page != 0 || pas.is_some_and(|t| t < page || base % t != 0) {
                return Err("alignement VF BAR");
            }
            let mut fin = None;
            if let Some(t) = pas.filter(|_| base != 0 && total != 0) {
                let haut = t
                    .checked_mul(u64::from(total))
                    .and_then(|n| base.checked_add(n))
                    .filter(|&x| large || x <= 1 << 32)
                    .ok_or("debordement VF BAR")?;
                if self
                    .plages
                    .iter()
                    .flatten()
                    .any(|r| r.base < haut && r.fin.is_some_and(|f| base < f))
                {
                    return Err("chevauchement VF BAR");
                }
                if pf
                    .spans
                    .iter()
                    .flatten()
                    .any(|&(_, b, _)| base <= b && b < haut)
                    || registre.is_some_and(|r| {
                        r.plages()
                            .any(|p| p.source != 4 && p.bus < haut && base < p.bus + p.n)
                    })
                {
                    return Err("VF BAR contre exclusion PCI");
                }
                fin = Some(haut);
            }
            // Même un zéro ne démontre ni l'absence d'un BAR ni sa taille.
            non_borne |= fin.is_none();
            self.plages[i] = Some(PlageVf {
                base,
                large,
                pas,
                fin,
            });
            i += if large { 2 } else { 1 };
        }
        if actif {
            self.etat = Etat::Actives;
            if ctrl & 8 == 0 {
                return Err("VF actives sans MSE | DMA et IRQ inconnus");
            }
            if non_borne {
                return Err("VF actives | plage non bornee");
            }
            return Err("VF actives | routes CPU DMA IRQ non prouvees");
        }
        self.etat = Etat::Inactives;
        Ok(())
    }
}
