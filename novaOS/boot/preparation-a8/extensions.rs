// SPDX-License-Identifier: MIT
//! Bornes des voisins de VC en configuration étendue. Pas de lecture
//! des journaux, des numéros de série ou des cibles décrites.
use super::{R, marquer};

/// Versions dont le lecteur sait au moins identifier et borner la structure.
/// Une enveloppe connue peut encore être refusée, notamment pour DVSEC.
/// Le catalogue bilingue vérifie les 65536 masques sur les deux hôtes.
pub fn versions(id: u16) -> u16 {
    match id {
        0 => 0b11,
        1 | 7 => 0b110,
        2..=6
        | 8
        | 9
        | 0xb
        | 0xd..=0x10
        | 0x13
        | 0x15..=0x19
        | 0x1b
        | 0x1d..=0x1f
        | 0x22..=0x27
        | 0x2a => 0b10,
        _ => 0,
    }
}

fn champ(lire: &impl Fn(usize) -> u32, p: usize) -> R<u32> {
    match lire(p) {
        u32::MAX => Err("geometrie PCIe illisible"),
        x => Ok(x),
    }
}

// Le déclarant décrit ses liens, sans transférer la propriété de la cible.
// Les liens mémoire sont rejoués comme exclusions après retrait de la page.
pub(super) fn liens(pris: &mut [u64; 16], p: usize, lire: &impl Fn(usize) -> u32) -> R<u8> {
    marquer(pris, p + 4, 3)?;
    let n = (champ(lire, p + 4)? >> 8) as u8;
    if n == 0 {
        return Err("RCLD | liste vide");
    }
    marquer(pris, p + 16, 4 * n as usize)?;
    for i in 1..=n {
        let o = p + 16 * i as usize;
        let desc = champ(lire, o)?;
        if desc & 5 == 0 {
            continue;
        }
        if desc & 2 != 0 && desc & 4 != 0 {
            return Err("RCLD | association hors RCRB");
        }
        let lo = champ(lire, o + 8)?;
        let hi = champ(lire, o + 12)?;
        if desc & 2 == 0 {
            let base = u64::from(lo) | (u64::from(hi) << 32);
            if base == 0 || base & 4095 != 0 || base.checked_add(4096).is_none() {
                return Err("RCLD | page RCRB invalide");
            }
        }
    }
    Ok(n)
}

// Longueurs en DWORD après l'en-tête, toujours dans les 4096 octets
// de la fonction. Les voies sont celles du maximum déclaré par le lien.
pub(super) fn borner(
    pris: &mut [u64; 16],
    p: usize,
    id: u32,
    version: u32,
    express: Option<(usize, u16)>,
    lire: &impl Fn(usize) -> u32,
) -> R<()> {
    let corps = |bits: &mut [u64; 16], n| marquer(bits, p + 4, n);
    let suite = |bits: &mut [u64; 16], deja: usize, total: usize| {
        if total == deja {
            Ok(())
        } else {
            marquer(bits, p + 4 + 4 * deja, total - deja)
        }
    };
    match id {
        1 => {
            corps(pris, 10)?;
            let cap = champ(lire, p + 0x18)?;
            let racine = express.is_some_and(|(_, v)| matches!(v >> 4 & 15, 4 | 10));
            if cap & (1 << 18) != 0 {
                return Err("AER | journal Flit non borne");
            }
            let fin = if cap & (1 << 11) != 0 {
                17
            } else if racine {
                13
            } else {
                10
            };
            suite(pris, 10, fin)
        }
        3 | 6 | 0x1f | 0x22 | 0x25 => corps(pris, 2),
        4 => corps(pris, 3),
        7 => corps(pris, version as usize),
        0x16 => {
            corps(pris, 3)?;
            let n = (champ(lire, p + 4)? & 31) as usize + 1;
            suite(pris, 3, 3 + n.div_ceil(4))
        }
        0x17 => {
            corps(pris, 2)?;
            let cap = champ(lire, p + 4)?;
            match cap >> 9 & 3 {
                0 | 2 => Ok(()), // aucune ou dans MSI-X, jamais suivie
                1 => suite(pris, 2, 2 + (((cap >> 16 & 2047) + 1) as usize).div_ceil(2)),
                _ => Err("TPH | emplacement reserve"),
            }
        }
        0x19 | 0x26 | 0x27 | 0x2a => {
            let (o, ctrl) = express.ok_or("PCIe | largeur de lien absente")?;
            if o > 0xf0 || matches!(ctrl >> 4 & 15, 9 | 10) {
                return Err("PCIe | lien non applicable");
            }
            let largeur = ((champ(lire, o + 12)? >> 4) & 63) as usize;
            if !matches!(largeur, 1 | 2 | 4 | 8 | 12 | 16 | 32) {
                return Err("PCIe | largeur de lien inconnue");
            }
            let n = match id {
                0x19 => 2 + largeur.div_ceil(2),
                0x27 => 1 + largeur,
                _ => 7 + largeur.div_ceil(4),
            };
            corps(pris, n)
        }
        0x1d => {
            corps(pris, 2)?;
            let cap = champ(lire, p + 4)? & 0xffff;
            if cap & 32 != 0 {
                let n = ((cap >> 8) & 15) | ((cap >> 9) & 16);
                if !(4..=9).contains(&n) {
                    return Err("DPC | journal RP non borne");
                }
                suite(pris, 2, 7 + n as usize)?;
            }
            Ok(())
        }
        0x1e => corps(pris, 3),
        _ => Err("profil PCIe non borne"),
    }
}
