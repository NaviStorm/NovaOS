// SPDX-License-Identifier: MIT
//! Réservation d'observation CPU, sur un intervalle semi-ouvert. Aucun appel MMIO.
#[derive(Clone, Copy)]
pub struct Ressources<'a> {
    pub pci: &'a [u8],
    pub plateforme: &'a [u8],
    pub interdits: &'a [u8],
    pub pi_complet: bool,
    pub ecam_reserve: bool,
    pub pont: Option<(u64, u64)>,
}
impl<'a> Ressources<'a> {
    pub fn lire(p: &'a [u8]) -> Option<Self> {
        let d = p.get(..16)?;
        if &d[..8] != b"NVMMIO01"
            || d[10] > 1
            || d[11] > 1
            || d[13] > 1
            || d[14..].iter().any(|b| *b != 0)
            || (d[10] == 0 && (d[9] != 0 || d[12] != 0 || d[13] != 0))
        {
            return None;
        }
        let milieu = 16 + 16 * usize::from(d[8]);
        let fin = milieu + 16 * usize::from(d[9]);
        let suite = fin + 16 * usize::from(d[12]);
        let s = Self {
            pci: p.get(16..milieu)?,
            plateforme: p.get(milieu..fin)?,
            interdits: p.get(fin..suite)?,
            pi_complet: d[10] == 1,
            ecam_reserve: d[13] == 1,
            pont: if d[11] == 0 {
                None
            } else {
                Some(plages(p.get(suite..suite + 16)?).next()?)
            },
        };
        for (base, n) in plages(s.pci)
            .chain(plages(s.plateforme))
            .chain(plages(s.interdits))
        {
            if n == 0 || base.checked_add(n).is_none() {
                return None;
            }
        }
        Some(s)
    }
}
pub fn plages(p: &[u8]) -> impl Iterator<Item = (u64, u64)> + '_ {
    p.chunks_exact(16).map(|d| {
        (
            u64::from_le_bytes(d[..8].try_into().unwrap()),
            u64::from_le_bytes(d[8..].try_into().unwrap()),
        )
    })
}

pub fn attribuer(
    page: u64,
    unites: &[u64],
    r: Ressources<'_>,
    source_q35: Option<(u64, u64)>,
) -> Result<&'static str, &'static str> {
    let fin = page.checked_add(4096).ok_or("geometrie DRHD")?;
    if page == 0 || page % 4096 != 0 || unites.iter().filter(|p| **p == page).count() != 1 {
        return Err("unite absente ou dupliquee");
    }
    if plages(r.pci).any(|(b, n)| b < fin && b + n > page) {
        return Err("conflit BAR/fenetre PCI");
    }
    if plages(r.interdits).any(|(b, n)| b < fin && b + n > page) {
        return Err("ressource PI occupee ou incompatible");
    }
    let mut source = None;
    for (b, n) in plages(r.plateforme) {
        if b >= fin || b + n <= page {
            continue;
        }
        if source.is_some()
            || !r.pi_complet
            || (b | n) % 4096 != 0
            || n / 4096 > unites.len() as u64
            || !(b..b + n)
                .step_by(4096)
                .all(|p| unites.iter().filter(|u| **u == p).count() == 1)
        {
            return Err("ressource PI ambigue ou trop large");
        }
        source = Some("PI GCD");
    }
    if let Some((b, n)) = source_q35 {
        if b != page || !(0xc0..=4096).contains(&n) {
            return Err("fenetre Q35 contradictoire");
        }
        return Ok(source.unwrap_or("FlatView Q35 labo"));
    }
    source.ok_or(if r.pi_complet {
        "aucune aperture PI attribuable"
    } else {
        "carte PI indisponible"
    })
}

/// Sous-ensemble commun des PCIEXBAR Intel (Q35, SKL-H, TGL-U). Les
/// encodages plus récents et les étendues mal alignées restent inconnus.
pub fn ecam_decode(reg: u64) -> Option<(u64, u64)> {
    let n = match (reg >> 1) & 7 {
        0 => 256u64 << 20,
        1 => 128u64 << 20,
        2 => 64u64 << 20,
        _ => return None,
    };
    let base = reg & !7;
    (reg & 1 != 0 && base != 0 && base % (n) == 0 && base.checked_add(n)? <= 1u64 << 39)
        .then_some((base, n))
}
/// MCFG donne la base du bus zéro et la plage de bus exposée. Le firmware
/// peut n'exposer qu'une partie du décodeur. Aucune adresse hors MCFG n'est admise.
pub fn bus_annonces(base:u64, octets:u64, entrees:impl Iterator<Item=(u64,u16,u8,u8)>)
    -> Result<u8,&'static str>
{
    let fin=base.checked_add(octets).ok_or("fin PCIEXBAR")?;
    let mut dernier=None;
    for (adresse,segment,first,last) in entrees {
        if first>last {return Err("bus MCFG inverses");}
        let debut=adresse.checked_add(u64::from(first)<<20).ok_or("debut MCFG")?;
        let limite=adresse.checked_add((u64::from(last)+1)<<20).ok_or("fin MCFG")?;
        if segment==0 && first==0 && adresse==base && limite<=fin {
            if dernier.replace(last).is_some() {return Err("MCFG dupliquee");}
        } else if (segment==0 && first==0) || (debut<fin && base<limite) {
            return Err("PCIEXBAR et MCFG discordants ou partages");
        }
    }
    dernier.ok_or("bus zero PCIEXBAR absent de MCFG")
}
pub fn mch_decode(reg: u64) -> Option<u64> {
    let base = reg & !1;
    // Sous-ensemble commun aligné à 64 Kio du décodeur MCHBAR. Refus des
    // bits supérieurs ou réservés, y compris d'une aperture désactivée.
    (reg & 1 != 0 && base != 0 && base % 65536 == 0 && base.checked_add(65536)? <= 1u64 << 39)
        .then_some(base)
}
pub fn vtd_decode(reg: u64) -> Option<u64> {
    let base = reg & !1;
    (reg & 1 != 0 && base != 0 && base % 4096 == 0 && base.checked_add(4096)? <= 1u64 << 39)
        .then_some(base)
}

/// Two raw reads precede decoding. A disabled BAR carries no attribution.
pub fn decodeurs_stables(a: [u64; 2], b: [u64; 2]) -> Result<[Option<u64>; 2], &'static str> {
    if a != b { return Err("decodeurs VT-d instables"); }
    let mut pages = [None; 2];
    for (page, valeur) in pages.iter_mut().zip(a) {
        if valeur & 1 != 0 {
            *page = Some(vtd_decode(valeur).ok_or("geometrie VT BAR active invalide")?);
        }
    }
    if pages[0].is_some() && pages[0] == pages[1] { return Err("decodeurs VT-d dupliques"); }
    Ok(pages)
}
