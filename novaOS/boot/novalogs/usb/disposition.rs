// SPDX-License-Identifier: MIT
//! Reconnaissance en lecture seule du profil v2. Aucun LBA lu sur disque ne commande une E/S.
//! L'appelant doit déjà tenir le bail de lecture du média pour toute la durée de l'opération.
use super::profil_v2 as profil;
use sha2::{Digest, Sha256};

pub type Secteur = [u8; 512];
#[derive(Debug, PartialEq, Eq)]
pub enum Erreur {
    Lecture, Geometrie, PartitionEfi, Mbr, EnteteGpt, EntreesGpt, Fat, Plein,
}
#[derive(Debug, PartialEq, Eq)]
pub struct Emplacement {
    pub numero: usize,
    pub fichiers: [(u64, u64); 5],
}

fn crc32(p: &[u8]) -> u32 {
    let mut crc = !0u32;
    for &b in p {
        crc ^= u32::from(b);
        for _ in 0..8 {
            crc = (crc >> 1) ^ (0xedb88320 & 0u32.wrapping_sub(crc & 1));
        }
    }
    !crc
}

fn entete(ici: u64, autre: u64, table: u64, dernier: u64) -> Secteur {
    let mut s = [0; 512];
    s[..8].copy_from_slice(b"EFI PART");
    s[8..12].copy_from_slice(&0x10000u32.to_le_bytes());
    s[12..16].copy_from_slice(&92u32.to_le_bytes());
    for (i, n) in [(24, ici), (32, autre), (40, 34), (48, dernier-33), (72, table)] {
        s[i..i+8].copy_from_slice(&n.to_le_bytes());
    }
    s[56..72].copy_from_slice(&profil::GUID_DISQUE);
    s[80..84].copy_from_slice(&128u32.to_le_bytes());
    s[84..88].copy_from_slice(&128u32.to_le_bytes());
    s[88..92].copy_from_slice(&profil::CRC_TABLE.to_le_bytes());
    let crc = crc32(&s[..92]);
    s[16..20].copy_from_slice(&crc.to_le_bytes());
    s
}

/// Ce résultat décrit des plages. Il ne contient pas de capacité de publication.
/// La taille et la partition EFI proviennent de la remise du support, pas d'une étiquette FAT.
pub fn examiner(
    remise: &[u8; super::origine::OCTETS],
    mut lire: impl FnMut(u64, &mut Secteur) -> Result<(), Erreur>,
) -> Result<Emplacement, Erreur> {
    let origine = super::origine::Origine::lire(remise).map_err(|_| Erreur::PartitionEfi)?;
    // Le décodeur a vérifié que les 46 derniers octets contiennent exactement HD/GPT puis End.
    let fin = 56 + usize::from(u16::from_le_bytes([remise[48], remise[49]]));
    let hd = &remise[fin-46..fin];
    if origine.secteur != 512 || !(profil::MIN_BLOCS..=u64::from(u32::MAX)).contains(&origine.blocs) {
        return Err(Erreur::Geometrie);
    }
    if origine.esp != (profil::ESP, profil::PART) || hd[4..8] != 1u32.to_le_bytes() ||
        hd[24..40] != profil::GUID_ESP {
        return Err(Erreur::PartitionEfi);
    }
    let dernier = origine.blocs-1;
    let mut attendu = [0; 512];
    attendu[446..462].copy_from_slice(&[0,0,2,0,0xee,255,255,255,1,0,0,0,0,0,0,0]);
    attendu[458..462].copy_from_slice(&(dernier as u32).to_le_bytes());
    attendu[510..].copy_from_slice(&[0x55,0xaa]);
    let mut s = [0; 512];
    lire(0,&mut s)?;
    if s != attendu { return Err(Erreur::Mbr); }

    let mut empreinte = |debut: u64, n: u64, lire: &mut dyn FnMut(u64, &mut Secteur) -> Result<(), Erreur>| {
        let fin = debut.checked_add(n).filter(|v| *v <= origine.blocs).ok_or(Erreur::Geometrie)?;
        let mut h = Sha256::new();
        for lba in debut..fin {
            lire(lba,&mut s)?;
            h.update(s);
        }
        Ok::<[u8; 32], Erreur>(h.finalize().into())
    };
    for (ici, autre, table) in [(1,dernier,2), (dernier,1,dernier-32)] {
        lire(ici,&mut attendu)?;
        if attendu != entete(ici,autre,table,dernier) { return Err(Erreur::EnteteGpt); }
        if empreinte(table,32,&mut lire)? != profil::TABLE { return Err(Erreur::EntreesGpt); }
    }
    for &(debut,n,sha) in profil::METADONNEES {
        if empreinte(debut,n,&mut lire)? != sha { return Err(Erreur::Fat); }
    }
    for (i, fichiers) in profil::ZONES.iter().enumerate() {
        let mut libre = true;
        for &(debut,n) in fichiers {
            let fin = debut.checked_add(n).ok_or(Erreur::Geometrie)?;
            if debut < profil::LOG || fin > profil::LOG + profil::PART { return Err(Erreur::Geometrie); }
            for lba in debut..fin {
                lire(lba,&mut s)?;
                if s.iter().any(|b| *b != 0) { libre = false; break; }
            }
            if !libre { break; }
        }
        if libre { return Ok(Emplacement { numero: i+1, fichiers: *fichiers }); }
    }
    Err(Erreur::Plein)
}
