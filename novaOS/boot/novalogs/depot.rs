// SPDX-License-Identifier: MIT
//! Publication de fichiers par rôle. Aucune adresse de bloc n'est fournie par le producteur.
use super::courtier::{Origine, Plage, Refus, Transport};
use alloc::{format, string::String};
use core::fmt::Write;
use sha2::{Digest, Sha256};

const SECTEUR: usize = 512;
const TRANSFERT: usize = 2048;
pub const CAPACITES: [u64; 5] = [64, 128, 2049, 4, 1];
const NOMS: [&str; 4] = [
    "RAPPORT.JSON",
    "JOURNAL.TXT",
    "COLLECTE.BIN",
    "MANIFEST.JSON",
];

pub struct Fichiers<'a> {
    pub rapport: &'a [u8],
    pub journal: &'a [u8],
    pub collecte: &'a [u8],
}

/// Provenance vérifiée par l'autorité. Le courtier revalide disjonction et bornes.
/// Le propriétaire exclusif a vérifié que tout l'emplacement est vierge.
pub struct Reservation {
    pub origine: Origine,
    pub partition: Plage,
    pub fichiers: [Plage; 5],
    pub numero: u16,
}

impl Reservation {
    fn verifier(&self) -> Result<(), Refus> {
        let o = &self.origine;
        if o.taille_bloc != SECTEUR as u32
            || o.epoque == [0; 16]
            || o.incarnation == 0
            || o.generation == 0
            || o.domaine == 0
            || o.port == 0
            || o.slot == 0
            || !(1..=9999).contains(&self.numero)
            || self.partition.lba == 0
        {
            return Err(Refus::SansBail);
        }
        let fin = self
            .partition
            .lba
            .checked_add(self.partition.blocs)
            .ok_or(Refus::Geometrie)?;
        if fin > o.blocs {
            return Err(Refus::Geometrie);
        }
        let mut precedent = self.partition.lba;
        for (f, n) in self.fichiers.iter().zip(CAPACITES) {
            if f.blocs != n || f.lba < precedent {
                return Err(Refus::Geometrie);
            }
            precedent = f.lba.checked_add(n).ok_or(Refus::Geometrie)?;
            if precedent > fin {
                return Err(Refus::Geometrie);
            }
        }
        Ok(())
    }
}

fn hexadecimal(data: &[u8]) -> String {
    let mut s = String::with_capacity(data.len() * 2);
    for b in data {
        write!(s, "{b:02x}").expect("String");
    }
    s
}

pub struct Resultat {
    pub octets: usize,
    pub transferts: usize,
}

pub fn session(o: &Origine) -> String {
    hexadecimal(&o.epoque)
}

/// Consomme le bail, y compris si un FLUSH ou une relecture échoue.
/// Le backend garde les pages jusqu'à preuve indépendante de leur restitution.
pub fn publier<T: Transport>(
    transport: &mut T,
    bail: Reservation,
    donnees: Fichiers<'_>,
    budget_transferts: usize,
) -> Result<Resultat, Refus> {
    bail.verifier()?;
    let o = bail.origine;
    let verifier = |t: &T| {
        if t.identite_verrouillee()? != o {
            return Err(Refus::SansBail);
        }
        t.verifier_domaine_et_prets(&o)
    };
    verifier(transport)?;
    if donnees.rapport.is_empty()
        || donnees.journal.is_empty()
        || donnees.collecte.is_empty()
        || donnees.collecte.len() > (1 << 20) + 16
    {
        return Err(Refus::Geometrie);
    }
    let manifeste = format!(
        "{{\"format\":\"NovaOS/NOVALOGS/2\",\"slot\":\"BOOT{:04}\",\"session\":\"{}\",\"octets\":{{\"RAPPORT.JSON\":{},\"JOURNAL.TXT\":{},\"COLLECTE.BIN\":{}}}}}\n",
        bail.numero,
        session(&o),
        donnees.rapport.len(),
        donnees.journal.len(),
        donnees.collecte.len()
    );
    let charges = [
        donnees.rapport,
        donnees.journal,
        donnees.collecte,
        manifeste.as_bytes(),
    ];
    let mut sceau = String::new();
    let mut octets = 0usize;
    for ((nom, contenu), blocs) in NOMS.iter().zip(charges).zip(CAPACITES) {
        if contenu.len() as u64 > blocs * SECTEUR as u64 {
            return Err(Refus::Geometrie);
        }
        writeln!(sceau, "{}  {nom}", hexadecimal(&Sha256::digest(contenu))).expect("String");
        octets += contenu.len();
    }
    let tous = [
        charges[0],
        charges[1],
        charges[2],
        charges[3],
        sceau.as_bytes(),
    ];
    let transferts = tous.iter().map(|b| b.len().div_ceil(TRANSFERT)).sum();
    if transferts > budget_transferts {
        return Err(Refus::Geometrie);
    }
    // MANIFEST.JSON et le marqueur sont des fichiers texte de taille FAT fixe.
    // Les données binaires et le journal utilisent des zéros après la taille utile.
    for (i, (contenu, zone)) in tous.iter().zip(bail.fichiers).enumerate() {
        let mut lba = zone.lba;
        for tranche in contenu.chunks(TRANSFERT) {
            let taille = if i == 3 {
                zone.blocs as usize * SECTEUR
            } else {
                tranche.len().div_ceil(SECTEUR) * SECTEUR
            };
            let mut tampon = [0; TRANSFERT];
            let dst = &mut tampon[..taille];
            if i >= 3 {
                dst.fill(b' ');
            }
            dst[..tranche.len()].copy_from_slice(tranche);
            let blocs = (taille / SECTEUR) as u64;
            verifier(transport)?;
            transport.ecrire_flush_relire(&o, Plage { lba, blocs }, dst)?;
            verifier(transport)?;
            lba += blocs;
        }
    }
    Ok(Resultat {
        octets: octets + sceau.len(),
        transferts,
    })
}
