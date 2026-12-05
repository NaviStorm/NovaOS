// SPDX-License-Identifier: MIT
//! Suite TLV du relevé EFI. Aucune lecture matérielle et aucune autorité.
//! Même budget que NVPCID01. Publication de la longueur après le dernier TLV.
use alloc::vec::Vec;
type R<T> = Result<T, &'static str>;
const MAX: usize = (1 << 20) + 16;
const PLEIN: &str = "budget QR natif epuise";

// TLV 15. Groupes MCH et DRHD, même lorsque le parcours matériel a
// refusé la première page. Entrées little endian de 40 octets. Aucun
// handle, pointeur virtuel ou contenu des tables de traduction.
#[derive(Default)]
pub struct Cartes(Vec<u8>);
impl Cartes {
    pub fn ligne(&mut self, type_: u32, flags: u32, champs: [u64; 4]) -> R<()> {
        if self.0.len() > MAX - 40 {
            return Err(PLEIN);
        }
        self.0.try_reserve(40).map_err(|_| PLEIN)?;
        self.0.extend(type_.to_le_bytes());
        self.0.extend(flags.to_le_bytes());
        for mot in champs {
            self.0.extend(mot.to_le_bytes());
        }
        Ok(())
    }
}

pub struct Annexe<'a> {
    data: &'a mut Vec<u8>,
    debut: usize,
    fonctions: u32,
    unites: u32,
}
fn texte(s: &str) -> R<[u8; 2]> {
    Ok(u16::try_from(s.len()).map_err(|_| PLEIN)?.to_le_bytes())
}
impl<'a> Annexe<'a> {
    fn ouvrir(&mut self, genre: u8, etat: u8, index: u16, id: u64, n: usize) -> R<()> {
        let taille = n.checked_add(16).ok_or(PLEIN)?;
        if taille > MAX - self.data.len() {
            return Err(PLEIN);
        }
        self.data.try_reserve_exact(taille).map_err(|_| PLEIN)?;
        self.data.extend([genre, etat]);
        self.data.extend(index.to_le_bytes());
        self.data.extend((n as u32).to_le_bytes());
        self.data.extend(id.to_le_bytes());
        Ok(())
    }

    pub fn fonction(
        &mut self,
        (s, b, d): (u16, u8, u8),
        ident: u32,
        classe: u32,
        vue: Option<(Option<&str>, &[(u16, u32)])>,
    ) -> R<()> {
        let (etat, motif, mots) = match vue {
            Some((None, m)) => (0, "", m),
            Some((Some(e), m)) => (1, e, m),
            None => (2, "sans observation independante", &[][..]),
        };
        let n = texte(motif)?;
        let taille = mots
            .len()
            .checked_mul(6)
            .and_then(|t| t.checked_add(10 + motif.len()))
            .ok_or(PLEIN)?;
        self.ouvrir(
            13,
            etat,
            0,
            (u64::from(s) << 16) | (u64::from(b) << 8) | u64::from(d),
            taille,
        )?;
        self.data.extend(ident.to_le_bytes());
        self.data.extend(classe.to_le_bytes());
        self.data.extend(n);
        self.data.extend_from_slice(motif.as_bytes());
        for &(p, x) in mots {
            if p > 4092 || p % 4 != 0 {
                return Err("mot ECAM invalide");
            }
            self.data.extend(p.to_le_bytes());
            self.data.extend(x.to_le_bytes());
        }
        self.fonctions += 1;
        Ok(())
    }

    // v3 distingue un veto matériel persistant des observations CPU.
    // Ne jamais produire ce format sans cartes et sans veto.
    pub fn lecture_cpu(&mut self) -> R<()> {
        let p=self.debut;
        if self.data[p+1]!=0 || self.data[p+2]!=2 || self.data[p+28..p+30]==[0,0]
            || self.data[p+30..p+32]!=[0,0] {
            return Err("annexe CPU sans preuve");
        }
        self.data[p+2]=3;
        Ok(())
    }

    pub fn cartes(&mut self, c: &Cartes) -> R<()> {
        if !c.0.is_empty() {
            self.ouvrir(15, 0, 1, 0, c.0.len())?;
            self.data.extend_from_slice(&c.0);
            self.data[self.debut + 2] = 2;
        }
        Ok(())
    }

    // Seulement pour une origine physique observée ou son refus explicite.
    // Aucun numéro de série, GUID, pointeur d'anneau ou capacité de transfert.
    pub fn origine(
        &mut self,
        chemin: Option<(u32, u32, u64, Option<u8>, u8, &[(u8, u8)])>,
        motif: &str,
    ) -> R<()> {
        if self.data[self.debut + 2] != 2 {
            return Ok(());
        }
        if motif.is_empty() || !motif.is_ascii() {
            return Err("motif USB");
        }
        if let Some((rid, secteur, blocs, lun, gcd, route)) = chemin {
            if !(1..=6).contains(&route.len()) {
                return Err("profondeur USB");
            }
            self.ouvrir(16, 0, 1, rid.into(), 16 + 2 * route.len() + motif.len())?;
            self.data.extend(secteur.to_le_bytes());
            self.data.extend(blocs.to_le_bytes());
            self.data
                .extend(lun.map(u16::from).unwrap_or(256).to_le_bytes());
            self.data.extend([gcd, route.len() as u8]);
            for &(port, interface) in route {
                self.data.extend([port, interface]);
            }
        } else {
            self.ouvrir(16, 1, 1, 0, motif.len())?;
        }
        self.data.extend_from_slice(motif.as_bytes());
        Ok(())
    }

    /// Extension de diagnostic seulement. Aucun pointeur de table ni jeton.
    pub fn ethernet(&mut self,rid:u32,s:&str)->R<()>{
        if s.is_empty() || !s.bytes().all(|b|b==10 || (32..=126).contains(&b)){
            return Err("texte Ethernet invalide")
        }
        self.ouvrir(17,1,1,u64::from(rid),s.len())?;
        self.data.extend_from_slice(s.as_bytes());
        Ok(())
    }

    pub fn unite(&mut self, seg: u16, p: u64, v: Result<(u32, u64, u64, u32, u32), &str>) -> R<()> {
        match v {
            Ok((ver, cap, ecap, gsts, fsts)) => {
                self.ouvrir(14, 0, seg, p, 28)?;
                self.data.extend(ver.to_le_bytes());
                self.data.extend(cap.to_le_bytes());
                self.data.extend(ecap.to_le_bytes());
                self.data.extend(gsts.to_le_bytes());
                self.data.extend(fsts.to_le_bytes());
            }
            Err(m) => {
                self.ouvrir(14, 1, seg, p, m.len())?;
                self.data.extend_from_slice(m.as_bytes());
            }
        }
        self.unites += 1;
        Ok(())
    }
}

pub fn ajouter(
    data: &mut Vec<u8>,
    retraits: usize,
    doute: bool,
    veto: &str,
    arret: &str,
    remplir: impl FnOnce(&mut Annexe<'_>) -> R<()>,
) -> R<()> {
    let debut = data.len();
    if !(16..=MAX).contains(&debut)
        || &data[..8] != b"NVPCID01"
        || data[8..12] != (debut as u32).to_le_bytes()
    {
        return Err("prefixe EFI QR invalide");
    }
    let resultat = (|| {
        let (nv, na) = (texte(veto)?, texte(arret)?);
        let mut a = Annexe {
            data,
            debut,
            fonctions: 0,
            unites: 0,
        };
        a.ouvrir(
            12,
            u8::from(doute),
            1,
            retraits as u64,
            16 + veto.len() + arret.len(),
        )?;
        a.data.extend((debut as u32).to_le_bytes());
        a.data.extend([0; 8]);
        a.data.extend(nv);
        a.data.extend(na);
        a.data.extend_from_slice(veto.as_bytes());
        a.data.extend_from_slice(arret.as_bytes());
        remplir(&mut a)?;
        let i = a.debut + 20;
        a.data[i..i + 4].copy_from_slice(&a.fonctions.to_le_bytes());
        a.data[i + 4..i + 8].copy_from_slice(&a.unites.to_le_bytes());
        let taille = a.data.len() as u32;
        a.data[8..12].copy_from_slice(&taille.to_le_bytes());
        Ok(())
    })();
    if resultat.is_err() {
        data.truncate(debut);
    }
    resultat
}
