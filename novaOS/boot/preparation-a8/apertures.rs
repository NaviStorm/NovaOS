// SPDX-License-Identifier: MIT
//! Réservation d'observation CPU, sur un intervalle semi-ouvert. Aucun appel MMIO.
#[derive(Clone, Copy)]
pub struct Ressources<'a> {
    pub pci: &'a [u8],
    pub fixes: &'a [u8],
    pub plateforme: &'a [u8],
    pub interdits: &'a [u8],
    pub faits_pi: Option<&'a [u8]>,
    pub pi_complet: bool,
    pub ecam_reserve: bool,
    pub pont: Option<(u64, u64)>,
}
impl<'a> Ressources<'a> {
    pub fn conflit_fixe(&self, debut:u64, fin:u64) -> bool {
        // Intel 631120-002 §7.1.7. Enveloppes CPU de tous les bits BIOS
        // Decode Enable, y compris les miroirs. Aucune lecture de BDE ou flash.
        let bios = !self.fixes.is_empty() && ((debut < 0x10_0000 && 0xe_0000 < fin) ||
            (debut < 0x1_0000_0000 && 0xff00_0000 < fin));
        bios || plages(self.fixes).any(|(b,n)| b<fin && debut<b+n)
    }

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
            fixes: &[],
            faits_pi: None,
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

/// Only the separately built laboratory observer can supply this window.
#[cfg(any(test, feature = "mmio-temoin-q35"))]
pub fn attribuer_temoin(
    page: u64,
    unites: &[u64],
    r: Ressources<'_>,
    fenetre_q35: (u64, u64),
) -> Result<&'static str, &'static str> {
    let fin = page.checked_add(4096).ok_or("geometrie DRHD")?;
    if page == 0 || page % 4096 != 0 || unites.iter().filter(|p| **p == page).count() != 1 {
        return Err("unite absente ou dupliquee");
    }
    if r.conflit_fixe(page,fin) { return Err("exclusion fixe PCI"); }
    if plages(r.pci).any(|(b, n)| b < fin && b + n > page) {
        return Err("conflit BAR/fenetre PCI");
    }
    if plages(r.interdits).any(|(b, n)| b < fin && b + n > page) {
        return Err("ressource PI occupee ou incompatible");
    }
    let mut couvert = false;
    for (b, n) in plages(r.plateforme) {
        if b >= fin || b + n <= page {
            continue;
        }
        if couvert
            || !r.pi_complet
            || (b | n) % 4096 != 0
            || n / 4096 > unites.len() as u64
            || !(b..b + n)
                .step_by(4096)
                .all(|p| unites.iter().filter(|u| **u == p).count() == 1)
        {
            return Err("ressource PI ambigue ou trop large");
        }
        couvert = true;
    }
    let (b, n) = fenetre_q35;
    if b != page || !(0xc0..=4096).contains(&n) {
        return Err("fenetre Q35 contradictoire");
    }
    Ok("FlatView Q35 labo")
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
#[path = "geometrie_ecam.rs"]
pub mod geometrie;
pub fn vtd_decode(reg: u64) -> Option<u64> {
    let base = reg & !1;
    (reg & 1 != 0 && base != 0 && base % 4096 == 0 && base.checked_add(4096)? <= 1u64 << 39)
        .then_some(base)
}

/// V3 conserve une description pour chaque veto PI, dans le même ordre.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct FaitPi {
    pub base: u64,
    pub taille: u64,
    pub capacites: u64,
    pub attributs: u64,
    pub genre: u32,
    pub titulaire: u32,
}
impl FaitPi {
    pub fn lire(e: &[u8]) -> Option<Self> {
        if e.len() != 40 {
            return None;
        }
        let mot = |i: usize| u64::from_le_bytes(e[i..i + 8].try_into().unwrap());
        let f = Self {
            base: mot(0),
            taille: mot(8),
            capacites: mot(16),
            attributs: mot(24),
            genre: mot(32) as u32,
            titulaire: (mot(32) >> 32) as u32,
        };
        (matches!(f.genre, 1..=6)
            && matches!(f.titulaire, 0..=3 | 5 | 7 | 9 | 17 | 33 | 65 | 129 | 257 | 513 | 1025 | 2049 | 4097)
            && f.taille != 0
            && f.base.checked_add(f.taille).is_some())
        .then_some(f)
    }

    // Producteur observé avant EBS, jamais une délégation. Ne pas
    // réutiliser ce chemin pour PCIEXBAR, un BAR de pilote ou un bail.
    pub fn producteur_chipset(self, titre: (u64, u64)) -> Result<(), &'static str> {
        if (self.base, self.taille) != titre {
            return Err("PI et decodeur de tailles ou bases differentes");
        }
        if self.genre != 3 {
            return Err("PI hors MMIO chipset");
        }
        match self.titulaire {
            33 | 65 => (),
            129 => return Err("PI autre image Boot, producteur non etabli"),
            257 => return Err("PI image non exclusivement Boot"),
            513 => return Err("PI descripteur ou image non recoupe"),
            1025 => return Err("PI route du pont non recoupee"),
            2049 => return Err("PI protocole LoadedImage absent"),
            _ => return Err("PI titulaire non prouve pour ce decodeur"),
        }
        if self.capacites & 31 != 1
            || self.attributs & 1 == 0
            || self.attributs & !0x8000_0000_0002_5001 != 0
            || self.attributs & !self.capacites != 0
        {
            return Err("attributs PI MMIO incompatibles");
        }
        Ok(())
    }

    // Une réservation exacte sans titulaire concurrent ne fournit aucun
    // titre à elle seule. Le pont producteur ne peut couvrir que son ECAM.
    pub fn compatible(self, decodeur: (u64, u64), ecam: bool) -> bool {
        (self.base, self.taille) == decodeur
            && matches!(self.genre, 1 | 3)
            && (self.titulaire == 0
                || (ecam
                    && (matches!(self.titulaire, 5 | 7)
                        || (self.genre == 1 && self.titulaire == 9))))
            && self.capacites & 31 == 1
            && self.attributs & !0x8000_0000_0002_5001 == 0
    }
}

impl Ressources<'_> {
    pub fn verifier_faits(self)->Result<(), &'static str> {
        let Some(faits)=self.faits_pi else {return Ok(())};
        if faits.len()!=self.interdits.len()/16*40 || (!self.pi_complet && !faits.is_empty()) {
            return Err("taille faits PI");
        }
        let mut fin=0;
        for (plage,e) in plages(self.interdits).zip(faits.chunks_exact(40)) {
            let f=FaitPi::lire(e).ok_or("type ou titulaire PI")?;
            if plage!=(f.base,f.taille) || f.base<fin {return Err("geometrie faits PI")}
            fin=f.base+f.taille;
        }
        Ok(())
    }
    pub fn fait(self,i:usize)->Option<FaitPi> {
        FaitPi::lire(self.faits_pi?.chunks_exact(40).nth(i)?)
    }
}
