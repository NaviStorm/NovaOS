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
#[path = "decodeurs.rs"]
pub mod decodeurs;
#[path = "ressources_natives.rs"]
pub mod natives;
#[derive(Clone, Copy, Debug)]
pub struct Diagnostic {
    pub statistiques: Option<[u32;4]>,
    pub etape: u16, pub detail: u16, pub segment: u16, pub bus: u8, pub devfn: u8,
    pub dxe: Option<[u64;3]>,
    pub pont_efi: Option<[u64;3]>,
    pub route_spi: Option<[u64;5]>,
    pub brut: Option<[u64;3]>, pub cause: u8, pub statut: u64, pub hote: u8, pub pcie: u64, pub mch: u64,
}
impl Diagnostic {
    pub fn descripteur(self) -> &'static str {
        match self.cause {
            0=>"ok",1=>"fin absente/tronquee",2=>"type non pris en charge",3=>"taille/type invalide",
            4=>"traduction/decode non admis",5=>"intervalle contradictoire",6=>"BAR non alignee/type",
            7=>"RAM firmware illisible",8=>"ressource attendue absente",9=>"checksum invalide",
            10=>"PCI SPI instable",12=>"route CPU SPI non prouvee",
            13=>"BAR SPI non programmee ou reservee",14=>"geometrie SPI contradictoire",15=>"revision SPI inconnue",_=>"inconnu",
        }
    }
    pub fn operation(self) -> &'static str {
        match self.etape {
            0=>"complet", 1=>"handles PCI", 2=>"budget inventaire", 3=>"identite PCI",
            4=>"carte memoire EFI", 5=>"handles ponts racines", 6=>"protocole racine",
            7=>"Configuration racine", 8=>"descripteur racine", 9=>"protocole/type PCI",
            10=>"lecture ROM", 11=>"ROM active sans taille", 12=>"fenetre pont PCI",
            13=>"BAR basse/type", 14=>"BAR haute", 15=>"GetBarAttributes",
            16=>"descripteur BAR", 17=>"adresse BAR contradictoire", 18=>"carte PI GCD",
            19=>"budget annexe", _=>"code inconnu",
        }
    }
}
const ENTETE: usize = 136;
pub const BUDGET: usize = 1 << 20;
fn mot(p: &[u8], i: usize) -> u32 {
    u32::from_le_bytes(p[i..i+4].try_into().unwrap())
}
fn large(p: &[u8], i: usize) -> u64 {
    u64::from_le_bytes(p[i..i+8].try_into().unwrap())
}
pub struct Rapport<'a> {
    pub origines: Option<natives::Registre<'a>>,
    pub diagnostic: Option<Diagnostic>,
    pub ressources: Option<apertures::Ressources<'a>>,
    pub fixes_observees: &'a [u8],
    pub secure: bool,
    pub modele: Option<&'a str>,
    pub fonctions: alloc::vec::Vec<Fonction>,
}
pub fn lire(page: &[u8]) -> Result<Rapport<'_>, &'static str> {
    let v2 = page.starts_with(b"NVPCIR02");
    let debut = if v2 { ENTETE } else { 80 };
    if v2 {
        if !(ENTETE..=BUDGET).contains(&page.len()) || mot(page,80) as usize != page.len() {
            return Err("taille remise PCI R2");
        }
    } else if page.len() != 4096 || &page[..8] != b"NOVA8PCI" {
        return Err("remise absente");
    }
    if !matches!(page[8], 1 | 2) {
        return Err("etat Secure Boot indetermine");
    }
    if page[9] != 1 {
        return Err(if v2 {
            match u16::from_le_bytes([page[88],page[89]]) {
                1=>"PCI I/O : enumeration indisponible", 2=>"budget inventaire PCI",
                3=>"identite ou configuration PCI illisible", _=>"inventaire PCI incomplet"
            }
        } else {"inventaire PCI incomplet"});
    }
    let n = usize::from(u16::from_le_bytes([page[10], page[11]]));
    let records = page
        .get(debut..debut + 16 * n)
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
    let mut origines = None;
    let mut diagnostic=None;
    let mut fixes_observees: &[u8]=&[];
    if v2 || version != 0 {
        let revision = if v2 {0x4d440300} else {version & !255};
        if !matches!(revision, 0x4d440100 | 0x4d440200 | 0x4d440300) {
            return Err("version inventaire PCIe");
        }
        let count = if v2 {mot(page,84) as usize} else {(version & 255) as usize};
        if count>n {return Err("nombre observations PCIe");}
        let start = debut + 16 * n;
        let annexe = page
            .get(start..start + 16 * count)
            .ok_or("taille annexe PCIe")?;
        if v2 {
            let mut d=Diagnostic {
                brut:None, dxe:None, route_spi:None, pont_efi:None, statistiques:None,
                etape:u16::from_le_bytes([page[88],page[89]]),
                detail:u16::from_le_bytes([page[90],page[91]]),
                segment:u16::from_le_bytes([page[92],page[93]]),
                bus:page[94], devfn:page[95], statut:large(page,96),
                pcie:large(page,104), mch:large(page,112), hote:page[120], cause:page[123],
            };
            let mut rest=&page[start+annexe.len()..];
            let mut fixes=0;
            if matches!(version,0x46590001|0x46590002|0x46590003) {
                let fin=rest.len().checked_sub(32).ok_or("statistiques PCI absentes")?;
                let stats=&rest[fin..];
                if &stats[..8]!=b"NVSTAT01" || mot(stats,28)!=0 {return Err("statistiques PCI inconnues");}
                fixes=mot(stats,8) as usize;
                let taille=fixes.checked_mul(24).ok_or("taille des faits PCI")?;
                let debut=fin.checked_sub(taille).ok_or("faits PCI tronques")?;
                fixes_observees=&rest[debut..fin];
                rest=&rest[..debut];
                if matches!(version,0x46590002|0x46590003) {
                    if d.etape!=0 || d.detail & !63!=0 || (d.detail&32!=0 && page[121]!=0) {
                        return Err("provenance native partielle");
                    }
                    let taille=(mot(page,124) as usize).checked_mul(32).ok_or("taille origines")?;
                    let borne=rest.len().checked_sub(taille).ok_or("origines tronquees")?;
                    let (plages,annexe)=rest.split_at(borne);
                    origines=Some(natives::Registre::lire(annexe,plages,fixes_observees,&fonctions)?);
                    rest=plages;
                }
                let comptes=[mot(stats,12),mot(stats,16),mot(stats,20),mot(stats,24)];
                if comptes[0] as usize>n || comptes[2] as u64+comptes[3] as u64>u64::from(comptes[1]) ||
                    fixes>comptes[2] as usize+comptes[3] as usize || (d.etape==0 && (comptes[0] as usize!=n ||
                    comptes[1]!=mot(page,124))) {return Err("comptage PCI contradictoire");}
                d.statistiques=Some(comptes);
                for e in fixes_observees.chunks_exact(24) {
                    let seg=u16::from_le_bytes([e[14],e[15]]);
                    let bar=mot(e,8);
                    if large(e,0)&4095!=0 || large(e,0).checked_add(4096).is_none() ||
                        bar&0xff7!=0 || bar&!4095==0 || e[16..18]!=[0,0xfd] ||
                        e[18..].iter().any(|&v|v!=0) ||
                        !fonctions.iter().any(|f| f.segment==seg && f.bus==0 && f.devfn==0xfd &&
                            f.ident==0xa0a48086 && f.classe_pci()==0x0c8000 && matches!(f.classe as u8,0|0x10|0x20) && f.pont.is_none()) {
                        return Err("identite ou geometrie SPI");
                    }
                }
            }
            if !matches!(version,0|0x46590001|0x46590002|0x46590003) || d.hote>5 || page[121]>1 || page[122]>1 || (d.etape==0 && page[123]!=0) ||
                (d.hote<4 && d.pcie!=0) || (d.hote!=4 && d.mch!=0) {
                return Err("entete ressources incoherente");
            }
            if d.etape==0 {
                let pci=mot(page,124) as usize;
                let mmio=mot(page,128) as usize;
                let autre=mot(page,132) as usize;
                let faits_pi=if version==0x46590003 {
                    let taille=autre.checked_mul(40).ok_or("taille faits PI")?;
                    let borne=rest.len().checked_sub(taille).ok_or("faits PI tronques")?;
                    let (plages,faits)=rest.split_at(borne);
                    rest=plages;
                    Some(faits)
                } else {None};
                if fixes>pci || pci+mmio+autre!=rest.len()/16 || rest.len()%16!=0 ||
                    (page[121]==0 && (mmio!=0 || autre!=0 || page[122]!=0)) ||
                    apertures::plages(rest).any(|(b,n)| n==0 || b.checked_add(n).is_none()) {
                    return Err("taille ou geometrie ressources PCI");
                }
                let (p,r)=rest.split_at(16*pci);
                let (m,x)=r.split_at(16*mmio);
                let f=&p[..16*fixes];
                if apertures::plages(f).zip(fixes_observees.chunks_exact(24)).any(|((b,n),e)| n!=4096 || b!=large(e,0)) {
                    return Err("geometrie exclusion fixe");
                }
                ressources=Some(apertures::Ressources {pci:p,fixes:f,plateforme:m,interdits:x,faits_pi,
                    pi_complet:page[121]==1,ecam_reserve:page[122]==1,
                    pont:(d.hote>=4).then_some((d.pcie,d.mch))});
                ressources.unwrap().verifier_faits()?;
            } else {
                if page[124..136].iter().any(|b|*b!=0) { return Err("annexe partielle"); }
                if !rest.is_empty() {
                    if (d.etape==18 && d.detail==3 && rest.len()==88) ||
                        (d.etape==16 && d.cause==12 && rest.len()==104) {
                        let (erreur,pont)=rest.split_at(rest.len()-32);
                        if &pont[..8]!=b"NVHBRO01" || large(pont,8)>=u64::from(u32::MAX) {
                            return Err("diagnostic pont EFI invalide");
                        }
                        d.pont_efi=Some([large(pont,8),large(pont,16),large(pont,24)]);
                        rest=erreur;
                    }
                    let provenance=d.etape==18 && d.detail==3 && rest.len()==56;
                    let route=d.etape==16 && d.cause==12 && rest.len()==72;
                    if route {
                        let w=[large(rest,32),large(rest,40),large(rest,48),large(rest,56),large(rest,64)];
                        if w[4]>w[3] || (w[3]==0 && w[..3]!=[0;3]) ||
                            (w[3]!=0 && (w[2]==0 || w[0].checked_add(w[2]).is_none() || w[1].checked_add(w[2]).is_none())) {
                            return Err("geometrie diagnostic SPI");
                        }
                        d.route_spi=Some(w);
                    }
                    if !matches!(d.etape,16|18) || (!provenance && !route && rest.len()!=32) || &rest[..8]!=b"NVDERR01" {
                        return Err("annexe partielle");
                    }
                    if provenance { d.dxe=Some([large(rest,32),large(rest,40),large(rest,48)]); }
                    d.brut=Some([large(rest,8),large(rest,16),large(rest,24)]);
                }
            }
            diagnostic=Some(d);
        } else if revision == 0x4d440300 {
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
        origines,
        fixes_observees, diagnostic,
        ressources,
        secure: page[8] == 1,
        modele,
        fonctions,
    })
}

#[path = "photo_decodeurs.rs"]
pub mod photo_decodeurs;
