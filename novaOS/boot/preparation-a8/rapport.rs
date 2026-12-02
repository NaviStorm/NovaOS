// SPDX-License-Identifier: MIT
//! Format privé d'une page de remise. Les octets restants n'accordent aucun droit.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct ObservationPcie {
    pub etat: u8,
    pub commande: u8,
    pub type_port: u8,
    pub acs: Option<(u16, u16)>,
    pub disponibles: u8,
    pub actifs: u8,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Fonction {
    pub segment: u16,
    pub bus: u8,
    pub devfn: u8,
    pub ident: u32,
    pub classe: u32,
    pub pont: Option<(u8, u8)>,
    /// Octets observés de la commande, du type BAR0 et de la liste MSI/MSI-X.
    pub config_eth: Option<[u8; 3]>,
    pub pcie: Option<ObservationPcie>,
}
impl Fonction {
    /// Classe, sous-classe et interface du registre PCI 0x08, sans la révision.
    pub fn classe_pci(&self) -> u32 {
        self.classe >> 8
    }

    pub fn est_stockage(&self) -> bool {
        self.classe_pci() >> 16 == 0x01
    }
}
#[path = "apertures.rs"]
pub mod apertures;
pub struct Rapport<'a> {
    pub ressources: Option<apertures::Ressources<'a>>,
    pub secure: bool,
    pub modele: Option<&'a str>,
    pub fonctions: alloc::vec::Vec<Fonction>,
}
pub fn lire(page: &[u8]) -> Result<Rapport<'_>, &'static str> {
    if page.len() != 4096 || &page[..8] != b"NOVA8PCI" {
        return Err("remise absente");
    }
    if !matches!(page[8], 1 | 2) {
        return Err("etat Secure Boot indetermine");
    }
    if page[9] != 1 {
        return Err("inventaire PCI incomplet");
    }
    let n = usize::from(u16::from_le_bytes([page[10], page[11]]));
    let records = page
        .get(80..80 + 16 * n)
        .filter(|s| !s.is_empty())
        .ok_or("taille PCI")?;
    let champ = &page[12..76];
    let fin = champ.iter().position(|&b| b == 0).ok_or("modele SMBIOS")?;
    if !champ[..fin].iter().all(|b| (32..=126).contains(b)) {
        return Err("modele SMBIOS");
    }
    let modele = core::str::from_utf8(&champ[..fin])
        .ok()
        .filter(|s| !s.is_empty());
    let mut fonctions = alloc::vec::Vec::new();
    fonctions
        .try_reserve_exact(n)
        .map_err(|_| "memoire inventaire")?;
    for r in records.chunks_exact(16) {
        let f = Fonction {
            pcie: None,
            segment: u16::from_le_bytes([r[0], r[1]]),
            bus: r[2],
            devfn: r[3],
            ident: u32::from_le_bytes(r[4..8].try_into().unwrap()),
            classe: u32::from_le_bytes(r[8..12].try_into().unwrap()),
            pont: (r[12] == 1).then_some((r[14], r[15])),
            config_eth: (r[12] == 0 && r[10..12] == [0, 2] && r[13] & 0x80 != 0).then_some([
                r[13] & 7,
                r[14],
                r[15],
            ]),
        };
        if f.ident as u16 == 0xffff
            || fonctions
                .iter()
                .any(|g: &Fonction| (g.segment, g.bus, g.devfn) == (f.segment, f.bus, f.devfn))
        {
            return Err("identite PCI ambigue");
        }
        if f.pont.is_some() && (r[13] != f.bus || r[14] <= f.bus || r[15] < r[14]) {
            return Err("pont PCI ambigu");
        }
        fonctions.push(f);
    }
    let version = u32::from_le_bytes(page[76..80].try_into().unwrap());
    let mut ressources = None;
    if version != 0 {
        let revision = version & !255;
        if !matches!(revision, 0x4d440100 | 0x4d440200 | 0x4d440300) {
            return Err("version inventaire PCIe");
        }
        let count = (version & 255) as usize;
        let start = 80 + 16 * n;
        let annexe = page
            .get(start..start + 16 * count)
            .ok_or("taille annexe PCIe")?;
        if revision == 0x4d440300 {
            ressources = apertures::Ressources::lire(&page[start+annexe.len()..]);
        }
        for r in annexe.chunks_exact(16) {
            let mot = |off| u16::from_le_bytes([r[off], r[off + 1]]);
            let f = fonctions.get_mut(usize::from(mot(0))).ok_or("index PCIe")?;
            if f.pcie.is_some()
                || (f.segment, f.bus, f.devfn) != (mot(2), r[4], r[5])
                || !(f.pont.is_some()
                    || matches!(f.classe_pci() >> 16, 1 | 2)
                    || f.classe_pci() >> 8 == 0x0c03)
                || r[6] > match revision { 0x4d440100 => 2, 0x4d440200 => 5, _ => 6 }
                || r[6] > 2 && r[9..].iter().any(|b| *b != 0)
                || r[7] > 7
                || r[8] > 15
                || r[9] > 1
                || r[10] > 7
                || r[11] & !r[10] != 0
                || r[6] < 2 && r[8..].iter().any(|b| *b != 0)
                || r[6] == 0 && r[7] != 0
                || r[9] == 0 && (mot(12) != 0 || mot(14) != 0)
            {
                return Err("observation PCIe incoherente");
            }
            f.pcie = Some(ObservationPcie {
                etat: r[6],
                commande: r[7],
                type_port: r[8],
                acs: (r[9] == 1).then(|| (mot(12), mot(14))),
                disponibles: r[10],
                actifs: r[11],
            });
        }
        if fonctions.iter().any(|f| {
            f.pcie.is_none()
                && (f.pont.is_some()
                    || matches!(f.classe_pci() >> 16, 1 | 2)
                    || f.classe_pci() >> 8 == 0x0c03)
        }) {
            return Err("annexe PCIe incomplete");
        }
    }
    Ok(Rapport {
        ressources,
        secure: page[8] == 1,
        modele,
        fonctions,
    })
}
