// SPDX-License-Identifier: MIT
//! Bornes des voisins de VC en configuration étendue. Pas de lecture
//! des journaux, des numéros de série ou des cibles décrites.
use super::{R, Vue, marquer};
use core::cell::Cell;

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
        0x1e => corps(pris, 3),
        _ => Err("profil PCIe non borne"),
    }
}

// Faits PCI des correctifs dpc_log_size, Linux 7.4-rc2, quirks.c.
// Même filtre préventif en EFI (observations_pcie.h), concordance testée.
// L'identifiant seul ne prouve ni le défaut ni une taille de journal.
const PORTS_DPC_INTEL: &[u16] = &[
    0x461f, 0x462f, 0x463f, 0x466e, 0x8a1d, 0x8a1f, 0x8a21, 0x8a23,
    0x9a23, 0x9a25, 0x9a27, 0x9a29, 0x9a2b, 0x9a2d, 0x9a2f, 0x9a31,
    0xa72f, 0xa73f, 0xa76e,
];

fn port_dpc_intel(ident: u32) -> bool {
    ident as u16 == 0x8086 && PORTS_DPC_INTEL.contains(&((ident >> 16) as u16))
}

// Interdictions supplémentaires sur les dispositions documentées. Elles
// filtrent même un faux lien rencontré AVANT l'en-tête concerné. Ces offsets
// relatifs à une fonction n'autorisent jamais une lecture ou une attribution.
pub fn interdit(ident: u32, o: usize) -> bool {
    match ident {
        i if port_dpc_intel(i) => o >= 0xa08,
        0x139b_10de => (0x608..0x624).contains(&o),
        _ => false,
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Dpc {
    pub ident: u32,
    pub revision: u8,
    pub pos: u16,
    pub entete: u32,
    pub brut: u32,
    pub flags: u16,
    // Fin exclue de la réservation ECAM. Aucune taille de journal déduite.
    pub fin: Option<u16>,
    pub opaque: bool,
}

impl Dpc {
    pub fn flit(self) -> bool {
        // PCI Express Capabilities bit 15 (support), jamais Link Status 2.
        self.flags & 0x8000 != 0
    }

    pub fn annonce(self) -> u8 {
        let bas = ((self.brut >> 8) & 15) as u8;
        bas | if self.flit() {
            ((self.brut >> 9) & 16) as u8
        } else {
            0
        }
    }
}

// DPC v1. Ne lire ni Status/Source, ni les registres RP PIO, même sur
// le profil Intel. Le bitmap est commun aux en-têtes, corps et tables VC.
// Le lecteur ne publie la vue qu'après la chaîne entière et sa répétition.
pub(super) fn dpc(
    pris: &mut [u64; 16],
    v: &Vue,
    p: usize,
    h: u32,
    express: Option<(usize, u16)>,
    lire: &impl Fn(usize) -> u32,
    trace: &Cell<Option<Dpc>>,
) -> R<()> {
    if trace.get().is_some() {
        return Err("DPC | doublon");
    }
    let (_, flags) = express.ok_or("DPC | port PCIe absent")?;
    let port = flags >> 4 & 15;
    if !matches!(flags & 15, 1 | 2) || !matches!(port, 4 | 6) || v.pont.is_none() {
        return Err("DPC | type ou version du port");
    }
    marquer(pris, p + 4, 2)?;
    let brut = champ(lire, p + 4)?;
    let mut r = Dpc {
        ident: v.ident,
        revision: v.classe as u8,
        pos: p as u16,
        entete: h,
        brut,
        flags,
        fin: None,
        opaque: false,
    };
    trace.set(Some(r));
    if !r.flit() && brut & 0x2000 != 0 {
        return Err("DPC | bit 13 reserve sans support FLIT");
    }
    let n = r.annonce() as usize;
    let fin = if brut & 32 == 0 {
        if n != 0 {
            return Err("DPC | taille sans extension RP");
        }
        p + 12
    } else {
        if port != 4 {
            return Err("DPC | extension hors racine");
        }
        // Le champ à cinq bits est observable. Sa géométrie étendue
        // n'est pas qualifiée par ce lecteur, même si le lien est lent.
        if r.flit() {
            return Err("DPC | journal FLIT non qualifie");
        }
        if (4..=9).contains(&n) {
            p + 0x20 + 4 * n
        } else {
            // Linux 5459c0b7 et ses compléments utilisent 4 DW
            // pour son dump. Ici on ne corrige aucun registre ni compteur.
            // Profil réduit aux faits recoupés, chaîne terminée, place
            // pour la plus grande forme non FLIT et suffixe entier libre.
            if n != 0
                || !port_dpc_intel(v.ident)
                || v.classe != 0x0604_0001
                || flags & 15 != 2
                || brut != 0x20
                || p != 0xa00
            {
                return Err("DPC | journal RP non borne");
            }
            if h >> 20 != 0 {
                return Err("DPC | suffixe opaque non terminal");
            }
            if p + 0x20 + 4 * 9 > 4096 {
                return Err("DPC | suffixe tronque");
            }
            r.opaque = true;
            4096
        }
    };
    if fin > p + 12 {
        marquer(pris, p + 12, (fin - p - 12) / 4)?;
    }
    r.fin = Some(fin as u16);
    trace.set(Some(r));
    Ok(())
}
