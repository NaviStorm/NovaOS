// SPDX-License-Identifier: MIT
//! Projection des cartes déjà en RAM. Ni mapping ni lecture de registre.
//! L'ordre des groupes et les numéros de champs sont partagés avec relire.py.
use super::{
    annexe_optique::Cartes,
    firmware::mmio::Observation,
    rapport::{apertures, decodeurs, photo_decodeurs::Photo},
};

pub fn copier(obs: &Observation<'_>, photo: &Photo) -> Result<Cartes, &'static str> {
    let mut sortie = Cartes::default();
    let r = obs.ressources;
    let complet = r.is_some_and(|x| x.pi_complet && x.faits_pi.is_some());
    let mut cible = |genre: u32, b: u64, n: u64| -> Result<(), &'static str> {
        let z = b.checked_add(n).ok_or("fin cible PI")?;
        sortie.ligne(genre, complet as u32, [b, n, 0, 0])?;
        let touche = |a: u64, t: u64| a < z && a.saturating_add(t) > b;
        if !(40..=256).contains(&obs.pas) || obs.pas % 8 != 0 || obs.carte.len() % obs.pas != 0 {
            return Err("pas de collecte EFI");
        }
        for d in obs.carte.chunks_exact(obs.pas) {
            let mot = |i: usize| u64::from_le_bytes(d[i..i + 8].try_into().unwrap());
            let t = mot(24).checked_mul(4096).ok_or("taille EFI")?;
            if touche(mot(8), t) {
                sortie.ligne(
                    3,
                    mot(0) as u32,
                    [mot(8), t, mot(32), u64::from(mot(16) != 0)],
                )?;
            }
        }
        if let Some(r) = r {
            for (i, (a, t)) in apertures::plages(r.interdits).enumerate() {
                if !touche(a, t) {
                    continue;
                }
                if let Some(f) = r.fait(i) {
                    sortie.ligne(
                        4,
                        f.genre | (f.titulaire << 8),
                        [a, t, f.attributs, f.capacites],
                    )?;
                } else {
                    sortie.ligne(5, 0, [a, t, 0, 0])?;
                }
            }
            for (a, t) in apertures::plages(r.plateforme).filter(|&(a, t)| touche(a, t)) {
                sortie.ligne(6, 0, [a, t, 0, 0])?;
            }
        }
        if genre == 1 {
            for tour in 0..2 {
                for (i, v) in photo.vt[tour]
                    .iter()
                    .chain(&photo.voisins[tour])
                    .enumerate()
                {
                    if let Some(v) = v {
                        sortie.ligne(7, tour as u32, [i as u64, *v, 0, 0])?;
                    }
                }
            }
        } else {
            if obs.fonctions.len() != obs.unites.affectations.len() {
                return Err("association PCI/DRHD incomplete");
            }
            for (f, &p) in obs.fonctions.iter().zip(&obs.unites.affectations) {
                if b == p {
                    let rid =
                        (u32::from(f.segment) << 16) | (u32::from(f.bus) << 8) | u32::from(f.devfn);
                    sortie.ligne(8, rid, [0; 4])?;
                }
            }
        }
        Ok(())
    };
    if let Some((_, mch)) = r.and_then(|r| r.pont) {
        if let Some(f) = obs
            .fonctions
            .iter()
            .find(|f| (f.segment, f.bus, f.devfn) == (0, 0, 0))
        {
            if let Ok(famille) = decodeurs::famille(f.ident, f.classe) {
                if let Some(b) = famille.mch(mch) {
                    cible(1, b, famille.etendue_mch())?;
                }
            }
        }
    }
    for &p in &obs.unites.unites {
        cible(2, p, 4096)?;
    }
    Ok(sortie)
}
