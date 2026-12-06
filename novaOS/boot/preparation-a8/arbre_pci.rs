// SPDX-License-Identifier: MIT
//! Sous-arbre du BAR demandé, construit à partir du registre natif après EBS.
//! L'énumérateur fournit le chemin de bus corroboré, de la racine à la feuille.
//! La filiation délimite une ressource, elle ne délègue aucun droit.
use super::{Adresse, Plage, R, Vec};

pub(super) fn chemin(
    plages: impl Iterator<Item = Plage> + Clone,
    a: Adresse,
    ponts: &[Adresse],
    base: u64,
) -> R<((u64, u64), u64)> {
    if (a.1 == 0) != ponts.is_empty()
        || ponts.iter().enumerate().any(|(i, p)| {
            p.0 != a.0 || (i == 0) != (p.1 == 0) || p.1 >= a.1 || (i > 0 && p.1 <= ponts[i - 1].1)
        })
    {
        return Err("route BAR0 non directe");
    }
    let mut titres = plages
        .clone()
        .filter(|e| e.titulaire == a && e.registre == 16 && e.source == 1);
    let b = titres.next().ok_or("BAR0 sans titre")?;
    if titres.next().is_some()
        || b.role != 1
        || b.cpu != base
        || base == 0
        || b.n < 4096
        || !b.n.is_power_of_two()
        || base % b.n != 0
    {
        return Err("titre BAR0 ambigu");
    }
    let fin = base.checked_add(b.n).ok_or("fin BAR0")?;
    // Rang 0 = racine, i+1 = fenêtre du pont i. Pas d'inférence par la taille
    // (deux niveaux différents peuvent couvrir exactement les mêmes octets).
    let mut parents = Vec::new();
    parents
        .try_reserve_exact(ponts.len() + 1)
        .map_err(|_| "memoire arbre PCI")?;
    parents.resize(ponts.len() + 1, None);
    for e in plages.clone() {
        let z = e
            .cpu
            .checked_add(e.n)
            .filter(|_| e.n != 0)
            .ok_or("plage PCI invalide")?;
        if e.cpu != e.bus {
            return Err("translation PCI incertaine");
        }
        if e.source == 1 && e.titulaire == a && e.registre == 16 {
            continue;
        }
        let rang = if e.source == 4 && e.registre == 32 {
            ponts.iter().position(|p| *p == e.titulaire).map(|i| i + 1)
        } else if e.source == 0 && e.titulaire.0 == a.0 && e.touche(base, fin) {
            Some(0)
        } else {
            None
        };
        if rang.is_none() && !e.touche(base, fin) {
            continue;
        }
        if e.role != 4 || e.cpu > base || z < fin {
            return Err("alias BAR0");
        }
        if parents[rang.ok_or("producteur BAR0 ambigu")?]
            .replace((e.cpu, z))
            .is_some()
        {
            return Err("producteur BAR0 ambigu");
        }
    }
    let mut enfant = (base, fin);
    for parent in parents.into_iter().rev() {
        let p = parent.ok_or("route BAR0 incomplete")?;
        if enfant.0 < p.0 || enfant.1 > p.1 {
            return Err("fenetre hors parent");
        }
        enfant = p;
    }
    Ok(((enfant.0, enfant.1 - enfant.0), b.n))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn arbre_imbrique_et_dernier_octet() {
        let a = (0, 2, 0);
        let p = [(0, 0, 8), (0, 1, 0)];
        let plage = |cpu, n, titulaire, registre, source, role| Plage {
            cpu,
            bus: cpu,
            n,
            titulaire,
            registre,
            source,
            role,
        };
        let v = [
            plage(0x1000, 0x7000, (0, 0, 0), 0, 0, 4),
            plage(0x2000, 0x6000, p[0], 32, 4, 4),
            plage(0x4000, 0x4000, p[1], 32, 4, 4),
            plage(0x7000, 4096, a, 16, 1, 1),
        ];
        let lire = |v: &[Plage]| chemin(v.iter().copied(), a, &p, 0x7000);
        assert_eq!(lire(&v), Ok(((4096, 0x7000), 4096)));
        let mut x = v;
        x[1].n += 1;
        assert_eq!(lire(&x), Err("fenetre hors parent"));
        x = v;
        x[2].bus += 1;
        assert!(lire(&x).is_err());
        x = v;
        x[1] = v[2];
        assert!(lire(&x).is_err());
        x = v;
        x[2].n -= 1;
        assert!(lire(&x).is_err());
        assert!(lire(&v[1..]).is_err());
    }
}
