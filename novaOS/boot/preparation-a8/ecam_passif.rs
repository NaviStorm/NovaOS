// SPDX-License-Identifier: MIT
//! Inventaire descriptif. Une capacité inconnue garde sa taille indéterminée.
#[derive(Clone, Copy, PartialEq, Eq, Debug, Default)]
pub struct Inventaire {
    pub acs: Option<(u16, u16)>,
    pub supports: u8,
    pub actifs: u8,
    pub opaque: bool,
}
pub fn lire(lire: &dyn Fn(usize) -> Option<u32>) -> Result<Inventaire, &'static str> {
    fn une_vue(mut lire: impl FnMut(usize) -> Option<u32>) -> Result<Inventaire, &'static str> {
        let mut r = Inventaire::default();
        let mut occupe = [0u64; 16]; // Espace normatif de 4 Kio par fonction.
        let mut pos = 256;
        let mut mot = |p| lire(p).filter(|v| *v != u32::MAX).ok_or("illisible");
        while pos != 0 {
            if !(256..=4092).contains(&pos) || pos % 4 != 0 {
                return Err("pointeur invalide");
            }
            let i = pos / 4;
            if occupe[i / 64] & (1 << (i % 64)) != 0 {
                return Err("cycle ou chevauchement");
            }
            let tete = mot(pos)?;
            let id = tete & 65535;
            let v = (tete >> 16) & 15;
            if id == 65535 || id != 0 && v == 0 {
                return Err("entete invalide");
            }
            let mut n = 1;
            match id {
                0 => {}
                3 if v == 1 => {
                    n = 3;
                } // DSN : seule l'en-tête peut être lue.
                13 | 15 | 19 | 27 => {
                    if v != 1 {
                        return Err("version non prise en charge");
                    }
                    n = if id == 19 { 4 } else { 2 };
                    if i + n > 1024 {
                        return Err("capacite tronquee");
                    }
                    let x = mot(pos + 4)?;
                    if id == 13 {
                        if r.acs.replace((x as u16, (x >> 16) as u16)).is_some() {
                            return Err("ACS duplique");
                        }
                        if x & 32 != 0 {
                            let bits = (x >> 8) & 255;
                            n += (if bits == 0 { 256 } else { bits } as usize).div_ceil(32);
                        }
                    } else {
                        let (bit, masque) = match id {
                            15 => (1, 1 << 31),
                            19 => (2, 1),
                            _ => (4, 1 << 16),
                        };
                        if r.supports & bit != 0 {
                            return Err("capacite dupliquee");
                        }
                        r.supports |= bit;
                        if x & masque != 0 {
                            r.actifs |= bit;
                        }
                    }
                }
                _ => r.opaque = true,
            }
            if i + n > 1024 {
                return Err("capacite tronquee");
            }
            for j in i..i + n {
                let bit = 1u64 << (j % 64);
                if occupe[j / 64] & bit != 0 {
                    return Err("cycle ou chevauchement");
                }
                occupe[j / 64] |= bit;
            }
            pos = (tete >> 20) as usize;
        }
        Ok(r)
    }
    // Deux vues peuvent annoncer les mêmes fonctionnalités malgré un chaînage
    // différent. Garder les seuls DWORD effectivement lus, jamais le contenu DSN.
    let mut premiere = [u32::MAX; 1024];
    let a = une_vue(|offset| {
        let valeur = lire(offset)?;
        premiere[offset / 4] = valeur;
        Some(valeur)
    })?;
    let b = une_vue(|offset| {
        let valeur = lire(offset)?;
        (premiere[offset / 4] == valeur).then_some(valeur)
    });
    if b != Ok(a) {
        return Err("instable");
    }
    Ok(a)
}
