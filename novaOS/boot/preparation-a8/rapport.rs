// SPDX-License-Identifier: MIT
//! Format privé d'une page de remise. Les octets restants n'accordent aucun droit.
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
pub struct Rapport<'a> {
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
            segment: u16::from_le_bytes([r[0], r[1]]),
            bus: r[2],
            devfn: r[3],
            ident: u32::from_le_bytes(r[4..8].try_into().unwrap()),
            classe: u32::from_le_bytes(r[8..12].try_into().unwrap()),
            pont: (r[12] == 1).then_some((r[14], r[15])),
            config_eth: (r[12] == 0 && r[10..12] == [0,2] && r[13] & 0x80 != 0)
                .then_some([r[13] & 7, r[14], r[15]]),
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
    Ok(Rapport {
        secure: page[8] == 1,
        modele,
        fonctions,
    })
}
