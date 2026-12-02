//! Transport USB Mass Storage Bulk-Only. Le courtier sélectionne l'étendue.
//! Les deux pipes asynchrones restent privés au pilote xHCI.
use super::courtier::{Origine, Plage, Refus, Transport};

/// Chaque transfert exact exige un événement de complétion correspondant au TRB,
/// à l'endpoint, au slot et au bail. Une erreur conserve les tampons en quarantaine.
pub trait Pipes {
    fn origine(&self) -> Result<Origine, Refus>;
    fn domaine(&self, origine: &Origine) -> Result<(), Refus>;
    fn reserver(&mut self) -> Result<(Plage, [Plage; 3]), Refus>;
    fn sortie(&mut self, origine: &Origine, octets: &[u8]) -> Result<(), Refus>;
    fn entree(&mut self, origine: &Origine, octets: &mut [u8]) -> Result<(), Refus>;
}

pub struct BulkOnly<P> {
    pipes: P,
    prochain_tag: u32,
}

impl<P: Pipes> BulkOnly<P> {
    /// Le premier tag découle du transfert de propriété et suit le dernier tag
    /// acquitté du firmware. Un épuisement impose un nouveau bail.
    pub fn nouveau(pipes: P, dernier_tag: u32) -> Result<Self, Refus> {
        let prochain_tag = dernier_tag.checked_add(1).ok_or(Refus::Sequence)?;
        Ok(Self {
            pipes,
            prochain_tag,
        })
    }

    #[cfg(feature = "novalogs-diagnostic-q35")]
    pub(super) fn achever(self) -> P {
        self.pipes
    }

    #[cfg(test)]
    pub(super) fn terminer_test(self) -> P {
        self.pipes
    }

    fn identite(&self, o: &Origine) -> Result<(), Refus> {
        if self.pipes.origine()? != *o {
            return Err(Refus::SansBail);
        }
        self.pipes.domaine(o)
    }

    fn cbw(&mut self, o: &Origine, op: u8, plage: Plage, octets: u32) -> Result<u32, Refus> {
        self.identite(o)?;
        if o.lun > 15
            || plage.blocs == 0
            || plage
                .lba
                .checked_add(plage.blocs)
                .is_none_or(|fin| fin > o.blocs)
        {
            return Err(Refus::Geometrie);
        }
        // READ/WRITE/SYNCHRONIZE CACHE(10) pour le support 6C qualifié. Ne
        // jamais tronquer une adresse plus grande, ni émettre un FLUSH de longueur zéro.
        let lba = u32::try_from(plage.lba).map_err(|_| Refus::Geometrie)?;
        let n = u16::try_from(plage.blocs).map_err(|_| Refus::Geometrie)?;
        if lba.checked_add(u32::from(n) - 1).is_none() {
            return Err(Refus::Geometrie);
        }
        let tag = self.prochain_tag;
        self.prochain_tag = tag.checked_add(1).ok_or(Refus::Sequence)?;
        let mut cbw = [0u8; 31];
        cbw[..4].copy_from_slice(b"USBC");
        cbw[4..8].copy_from_slice(&tag.to_le_bytes());
        cbw[8..12].copy_from_slice(&octets.to_le_bytes());
        cbw[12] = if op == 0x28 { 0x80 } else { 0 };
        cbw[13] = o.lun;
        cbw[14] = 10;
        cbw[15] = op;
        cbw[17..21].copy_from_slice(&lba.to_be_bytes());
        cbw[22..24].copy_from_slice(&n.to_be_bytes());
        self.pipes.sortie(o, &cbw)?;
        Ok(tag)
    }

    fn csw(&mut self, o: &Origine, tag: u32) -> Result<(), Refus> {
        self.identite(o)?;
        let mut csw = [0u8; 13];
        self.pipes.entree(o, &mut csw)?;
        if &csw[..4] != b"USBS" || csw[4..8] != tag.to_le_bytes() || csw[8..13] != [0; 5] {
            return Err(Refus::Quarantaine);
        }
        self.identite(o)
    }
}

impl<P: Pipes> Transport for BulkOnly<P> {
    fn identite_verrouillee(&self) -> Result<Origine, Refus> {
        self.pipes.origine()
    }
    fn verifier_domaine_et_prets(&self, o: &Origine) -> Result<(), Refus> {
        self.pipes.domaine(o)
    }
    fn reservation_novalogs_exclusive(&mut self) -> Result<(Plage, [Plage; 3]), Refus> {
        self.pipes.reserver()
    }
    fn ecrire_flush_relire(&mut self, o: &Origine, p: Plage, data: &[u8]) -> Result<(), Refus> {
        // Limite du fichier préalloué actuel. Un format futur pourra segmenter
        // la relecture, tout en associant chaque commande à sa réservation.
        let mut relu = [0u8; 2048];
        let dst = relu.get_mut(..data.len()).ok_or(Refus::Geometrie)?;
        if data.is_empty()
            || p.blocs.checked_mul(u64::from(o.taille_bloc)) != Some(data.len() as u64)
        {
            return Err(Refus::Geometrie);
        }
        let n = data.len() as u32;
        let tag = self.cbw(o, 0x2a, p, n)?;
        self.identite(o)?;
        self.pipes.sortie(o, data)?;
        self.csw(o, tag)?;
        let tag = self.cbw(o, 0x35, p, 0)?;
        self.csw(o, tag)?;
        let tag = self.cbw(o, 0x28, p, n)?;
        self.identite(o)?;
        self.pipes.entree(o, dst)?;
        self.csw(o, tag)?;
        if data != dst {
            return Err(Refus::Quarantaine);
        }
        Ok(())
    }
}
