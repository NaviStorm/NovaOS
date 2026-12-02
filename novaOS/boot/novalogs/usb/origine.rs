// SPDX-License-Identifier: MIT
//! Observation de l'origine du chargeur. Aucune opération matérielle ni capacité.
pub const OCTETS: usize = 184;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Origine {
    pub segment: u16,
    pub bus: u8,
    pub devfn: u8,
    pub ident: u32,
    pub classe_revision: u32,
    pub route: [(u8, u8); 6],
    pub profondeur: usize,
    pub lun: Option<u8>,
    pub secteur: u32,
    pub blocs: u64,
    pub esp: (u64, u64),
    pub lecture_seule: bool,
    pub etat_xhci: Option<[u32; 7]>,
}

impl Origine {
    pub fn lire(p: &[u8]) -> Result<Self, &'static str> {
        if p.len() != OCTETS || &p[..8] != b"NVUSB001" || p[50] > 1 || p[51..56] != [0; 5] {
            return Err("format remise USB");
        }
        let u32le = |b: &[u8]| u32::from_le_bytes(b.try_into().unwrap());
        let u64le = |b: &[u8]| u64::from_le_bytes(b.try_into().unwrap());
        let n = usize::from(u16::from_le_bytes([p[48], p[49]]));
        let (mut dp, reste) = p[56..152].split_at_checked(n).ok_or("taille chemin USB")?;
        if reste.iter().any(|b| *b != 0) { return Err("octets apres chemin USB"); }

        // USB 2.0 §4.1.1. Six liaisons au maximum entre le contrôleur et la fonction.
        // On conserve les numéros UEFI, relatifs au parent, sans les confondre avec PORTSC.
        let mut route = [(0, 0); 6];
        let mut profondeur = 0;
        while dp.starts_with(&[3, 5, 6, 0]) {
            let noeud = dp.get(..6).ok_or("noeud USB tronque")?;
            if noeud[4] == 255 { return Err("port USB reserve"); }
            *route.get_mut(profondeur).ok_or("profondeur USB")? = (noeud[4], noeud[5]);
            profondeur += 1;
            dp = &dp[6..];
        }
        if profondeur == 0 { return Err("route USB concrete absente"); }
        let lun = if dp.starts_with(&[3, 0x11, 5, 0]) {
            let numero = *dp.get(4).ok_or("LUN tronque")?;
            dp = &dp[5..];
            Some(numero)
        } else { None };
        if dp.len() != 46 || dp[..4] != [4, 1, 42, 0] || dp[40..] != [2, 2, 0x7f, 0xff, 4, 0]
            || u32le(&dp[4..8]) == 0 || dp[24..40].iter().all(|b| *b == 0) {
            return Err("partition GPT du chargeur");
        }
        let ident = u32le(&p[12..16]);
        let classe_revision = u32le(&p[16..20]);
        if matches!(ident as u16, 0 | 0xffff) || classe_revision >> 8 != 0x0c0330 {
            return Err("identite xHCI");
        }
        let secteur = u32le(&p[20..24]);
        let blocs = u64le(&p[24..32]).checked_add(1).ok_or("capacite USB")?;
        let debut = u64le(&dp[8..16]);
        let longueur = u64le(&dp[16..24]);
        if !secteur.is_power_of_two() || secteur < 512 || blocs.checked_mul(secteur.into()).is_none()
            || debut < 2 || longueur == 0 || longueur - 1 != u64le(&p[32..40])
            || debut.checked_add(longueur).is_none_or(|fin| fin >= blocs) {
            return Err("geometrie disque ou partition contradictoire");
        }
        let etat_xhci = match u32le(&p[152..156]) {
            0 if p[156..].iter().all(|b| *b == 0) => None,
            1 => {
                let v: [u32; 7] = core::array::from_fn(|i| u32le(&p[156 + 4*i..160 + 4*i]));
                if v[0] >> 24 != 1 || v[0] & 255 < 32 || v[0] & 3 != 0 || v[1] >> 24 == 0 ||
                    v[6] > 1024 || (v[4] != 0 && (v[6] == 0 || v[4] & 255 != 1)) ||
                    (v[4] == 0 && v[5] != 0) { return Err("etat xHCI incoherent"); }
                Some(v)
            }
            _ => return Err("format observation xHCI"),
        };
        Ok(Self { segment: u16::from_le_bytes([p[8], p[9]]), bus: p[10], devfn: p[11],
            ident, classe_revision, route, profondeur, lun, secteur, blocs, esp: (debut, longueur),
            etat_xhci, lecture_seule: p[50] != 0 })
    }

    pub fn fonction(&self, pci: impl Iterator<Item = (u16, u8, u8, u32, u32)>) -> Result<usize, &'static str> {
        let mut index = None;
        for (i, (s, b, d, id, classe)) in pci.enumerate() {
            if (s, b, d) == (self.segment, self.bus, self.devfn) {
                if index.is_some() || (id, classe) != (self.ident, self.classe_revision) {
                    return Err("identite PCI contradictoire ou dupliquee");
                }
                index = Some(i);
            }
        }
        index.ok_or("controleur absent de PCI")
    }
}
