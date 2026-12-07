// SPDX-License-Identifier: MIT
//! La carte acceptée précède la normalisation Limine. Les deux cartes
//! restent opposables. Aucun octet du témoin ne constitue une preuve DMA.
use super::{Releve, lecture};
use alloc::vec::Vec;

pub(crate) struct Sortie {
    pub cle: usize,
    pas: usize,
    carte: Vec<u8>,
}

pub(crate) fn recevoir(mut copier: impl FnMut(&mut [u8]) -> bool) -> Releve<Sortie> {
    let mut entete = [0; 32];
    if !copier(&mut entete) || &entete[..8] != b"NOVAEBS1" {
        return Err("sortie Boot non etablie");
    }
    let mot = |i: usize| {
        usize::try_from(u64::from_le_bytes(entete[i..i + 8].try_into().unwrap()))
            .map_err(|_| "taille EBS")
    };
    let (cle, pas, n) = (mot(8)?, mot(16)?, mot(24)?);
    if !(40..=256).contains(&pas) || pas % 8 != 0 || !(pas..=65536).contains(&n) || n % pas != 0 {
        return Err("format carte EBS");
    }
    let mut carte = Vec::new();
    carte
        .try_reserve_exact(32 + n)
        .map_err(|_| "memoire carte EBS")?;
    carte.resize(32 + n, 0);
    if !copier(&mut carte) || carte[..32] != entete {
        return Err("remise EBS instable");
    }
    carte.copy_within(32.., 0);
    carte.truncate(n);
    Ok(Sortie { cle, pas, carte })
}
impl Sortie {
    pub(super) fn verifier(&self, page: u64, normalisee: &[u8], pas: usize) -> Releve<()> {
        if pas != self.pas
            || lecture::description_efi(&self.carte, self.pas, page)?
                != lecture::description_efi(normalisee, pas, page)?
        {
            return Err("cartes EBS et Limine divergentes");
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn sortie_et_carte_originale() {
        let mut b = alloc::vec![0u8;72];
        b[..8].copy_from_slice(b"NOVAEBS1");
        b[8] = 41;
        b[16] = 40;
        b[24] = 40;
        b[32] = 11;
        b[41] = 16;
        b[56] = 1;
        b[64] = 1;
        let lire = |x: &[u8]| {
            recevoir(|s| {
                s.copy_from_slice(&x[..s.len()]);
                true
            })
        };
        let a = lire(&b).unwrap();
        assert_eq!(a.cle, 41);
        a.verifier(4096, &b[32..], 40).unwrap();
        b[41] = 32;
        assert!(a.verifier(4096, &b[32..], 40).is_err());
        assert!(
            recevoir(|s| {
                s.copy_from_slice(&b[..s.len()]);
                if s.len() > 32 {
                    s[8] += 1
                }
                true
            })
            .is_err()
        );
        b[24] = 39;
        assert!(lire(&b).is_err());
        b[24] = 40;
        b[0] = 0;
        assert!(lire(&b).is_err());
    }
}
