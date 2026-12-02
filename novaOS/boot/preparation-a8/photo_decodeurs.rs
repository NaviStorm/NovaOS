// SPDX-License-Identifier: MIT
//! Copie de valeurs déjà observées. Ce module ne peut effectuer aucune E/S.
use super::decodeurs::{Famille, Portee};
extern crate alloc;
use self::alloc::format;
use self::alloc::string::String;

pub const NOMS: [&str; 7] = [
    "GFXVTBAR", "VTVC0BAR", "IPUVTBAR", "iTBT0", "iTBT1", "iTBT2", "iTBT3",
];

pub fn index(p: Portee) -> Option<usize> {
    match p {
        Portee::Graphique => Some(0),
        Portee::Defaut => Some(1),
        Portee::Ipu => Some(2),
        Portee::Thunderbolt(f @ 0..=3) => Some(3 + usize::from(f)),
        _ => None,
    }
}

#[derive(Default)]
pub struct Photo {
    pub hote: [Option<(u32, u64, u64)>; 2],
    pub vt: [[Option<u64>; 7]; 2],
    pub voisins: [[Option<u64>; 3]; 2],
}

fn paire(a: Option<u64>, b: Option<u64>) -> String {
    match (a, b) {
        (Some(x), Some(y)) if x == y => format!("{x:016x} stable"),
        (Some(x), Some(y)) => format!("{x:016x}/{y:016x} INSTABLE"),
        (Some(x), None) => format!("{x:016x} non confirme"),
        _ => "non lu".into(),
    }
}

impl Photo {
    pub fn tableau(&self, famille: Option<Famille>, mut ligne: impl FnMut(&str)) {
        let cap = self.hote.map(|h| h.map(|v| u64::from(v.0)));
        let vtdd = match cap {
            [Some(a), Some(b)] if a == b && a != u64::from(u32::MAX) => {
                if a & (1 << 23) != 0 {
                    "1"
                } else {
                    "0"
                }
            }
            _ => "?",
        };
        ligne(&format!("CAPID0_A {} VTDD {vtdd}", paire(cap[0], cap[1])));
        let Some(f) = famille else {
            ligne("Profil de decodeurs inconnu");
            return;
        };
        if f == Famille::Q35 {
            ligne("Q35 | aucun VT BAR du System Agent expose");
            return;
        }
        for (i, &off) in f.offsets().iter().enumerate() {
            let a = self.vt[0][i];
            let b = self.vt[1][i];
            let etat = match (a, b) {
                (Some(x), Some(y)) if x == y => {
                    if x & 1 != 0 {
                        "actif"
                    } else {
                        "inactif"
                    }
                }
                _ => "?",
            };
            ligne(&format!("{} +{off:04x} {} {etat}", NOMS[i], paire(a, b)));
        }
        let ep = self.hote.map(|h| h.map(|v| v.1));
        let dmi = self.hote.map(|h| h.map(|v| v.2));
        ligne(&format!(
            "EPBAR {} | DMIBAR {}",
            paire(ep[0], ep[1]),
            paire(dmi[0], dmi[1])
        ));
        for (i, nom) in [
            "EDRAM",
            if f == Famille::Skylake {
                "GDXC"
            } else {
                "REGBAR"
            },
            "TCSS",
        ]
        .iter()
        .enumerate()
        {
            if i < 2 || f == Famille::TigerLake {
                ligne(&format!(
                    "{nom} {}",
                    paire(self.voisins[0][i], self.voisins[1][i])
                ));
            }
        }
    }

    pub fn unite(&self, p: u64, role: Portee, resultat: Result<(), &str>) -> String {
        let i = index(role);
        let accord = i
            .and_then(|i| self.vt[0][i].zip(self.vt[1][i]))
            .map_or("?", |(a, b)| {
                if a != b {
                    "?"
                } else if super::apertures::vtd_decode(a) == Some(p) {
                    "oui"
                } else {
                    "non"
                }
            });
        let verdict = match resultat {
            Ok(()) => "exclusions OK | ATTRIBUE".into(),
            Err(e) => format!("exclusions non validees | REFUS {e}"),
        };
        format!(
            "DRHD {p:x} {} accord {accord} | {verdict}",
            i.map_or("?", |n| NOMS[n])
        )
    }
}
