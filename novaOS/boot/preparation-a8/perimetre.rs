// SPDX-License-Identifier: MIT
//! Périmètre conservateur par demandeur. Aucune sortie ne constitue un bail.
//! La portée DMAR sert au comptage des dépendances du moteur partagé.
//! Elle ne coupe jamais une arête P2P. Les RID incluent le segment.
use alloc::vec::Vec;
type R<T> = Result<T, &'static str>;

#[derive(Clone, Copy, Debug)]
pub struct Fonction {
    pub rid: u32,
    pub unite: u64,
    pub pont: Option<(u8, u8)>,
    pub commande: Option<u16>,
    pub acs: Option<(u16, u16)>,
    pub opaque: bool,
    pub stockage: bool,
    pub rmrr: bool,
}

/// Preuves externes requises en plus de la lecture ACS. Le producteur
/// physique ne les fournit pas encore. Utilisées pour les contre-épreuves.
pub struct Frontiere {
    pub pont: u32,
    pub alias_exhaustifs: bool,
    pub racine_sans_bypass: bool,
    pub translations_bornees: bool,
    pub routes_figees: bool,
}
pub struct Perimetre {
    pub membres: Vec<u32>,
    pub meme_unite: usize,
    pub stockage_unite: usize,
    pub actifs_ou_inconnus: usize,
    pub opaques: usize,
    pub reserves: usize,
    pub amont: Option<u32>,
}
fn parent(fs: &[Fonction], rid: u32) -> R<Option<usize>> {
    let bus = (rid >> 8) as u8;
    if bus == 0 {
        return Ok(None);
    }
    let mut parents = fs.iter().enumerate().filter(|(_, f)| {
        f.rid >> 16 == rid >> 16 && f.pont.is_some_and(|(s, z)| s == bus && s <= z)
    });
    let (i, _) = parents.next().ok_or("bus sans parent")?;
    if parents.next().is_some() {
        return Err("parent ambigu");
    }
    Ok(Some(i))
}
fn racine(p: &mut [usize], mut i: usize) -> usize {
    while i != p[i] {
        p[i] = p[p[i]];
        i = p[i]
    }
    i
}
fn unir(p: &mut [usize], a: usize, b: usize) {
    let i = racine(p, a);
    let j = racine(p, b);
    p[i] = j;
}
pub fn analyser(
    fs: &[Fonction],
    cible: u32,
    alias: &[(u32, u32)],
    preuves: &[Frontiere],
) -> R<Perimetre> {
    let index = |rid| {
        fs.binary_search_by_key(&rid, |f| f.rid)
            .map_err(|_| "RID absent")
    };
    if fs.windows(2).any(|w| w[0].rid >= w[1].rid) {
        return Err("RID duplique ou desordre");
    }
    let t = index(cible)?;
    let mut p = Vec::new();
    p.try_reserve_exact(fs.len())
        .map_err(|_| "memoire groupes")?;
    p.extend(0..fs.len());
    for (i, f) in fs.iter().enumerate() {
        if f.rid >> 16 != fs[t].rid >> 16 {
            return Err("isolation intersegment non prouvee");
        }
        if f.unite == 0 || f.unite & 4095 != 0 {
            return Err("DRHD inconnue");
        }
        if let Some((s, z)) = f.pont {
            if s <= ((f.rid >> 8) as u8)
                || s > z
                || fs[..i].iter().any(|x| {
                    x.rid >> 8 == f.rid >> 8 && x.pont.is_some_and(|(a, b)| s <= b && a <= z)
                })
            {
                return Err("fenetres de bus ambigues");
            }
        }

        if let Some(j) = parent(fs, f.rid)? {
            let pont = fs[j];
            if f.pont.is_some_and(|(_, z)| z > pont.pont.unwrap().1) {
                return Err("bus hors pont");
            }
            let mut pieces = preuves.iter().filter(|a| a.pont == pont.rid);
            // SV, redirections requête et complétion, transfert amont.
            // Refuser les détours egress/direct translated. Même une
            // coupure valide ne sépare pas deux pairs du même bus aval.
            let coupe = !pont.opaque
                && pont
                    .acs
                    .is_some_and(|(c, v)| c & v & 0x1d == 0x1d && v & !c == 0 && v & 0x60 == 0)
                && pieces.next().is_some_and(|a| {
                    a.alias_exhaustifs
                        && a.racine_sans_bypass
                        && a.translations_bornees
                        && a.routes_figees
                })
                && pieces.next().is_none();
            if !coupe {
                unir(&mut p, i, j)
            }
        }
        // Même bus, y compris les fonctions sœurs. Aucune frontière implicite.
        if i > 0 && fs[i - 1].rid >> 8 == f.rid >> 8 {
            unir(&mut p, i - 1, i)
        }
    }
    for &(a, b) in alias {
        unir(&mut p, index(a)?, index(b)?)
    }
    let mut r = Perimetre {
        membres: Vec::new(),
        meme_unite: 0,
        stockage_unite: 0,
        actifs_ou_inconnus: 0,
        opaques: 0,
        reserves: 0,
        amont: parent(fs, cible)?.map(|j| fs[j].rid),
    };
    r.membres
        .try_reserve_exact(fs.len())
        .map_err(|_| "memoire perimetre")?;
    for (i, f) in fs.iter().enumerate() {
        if fs[t].unite == f.unite {
            r.meme_unite += 1;
            r.stockage_unite += usize::from(f.stockage);
        }
        if racine(&mut p, t) == racine(&mut p, i) {
            r.membres.push(f.rid);
            r.actifs_ou_inconnus += usize::from(f.commande.is_none_or(|x| x & 4 != 0));
            r.opaques += usize::from(f.opaque);
            r.reserves += usize::from(f.rmrr);
        }
    }
    Ok(r)
}
