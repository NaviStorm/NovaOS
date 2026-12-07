// SPDX-License-Identifier: MIT
//! Exclusion pour une lecture mémoire issue du CPU uniquement.
//! Un port racine à décodage positif ne relaie pas une telle lecture
//! hors de ses fenêtres. Cette propriété ne porte ni sur les requêtes
//! émises en aval (y compris P2P), ni sur les interruptions.
use super::{Adresse, Fonction, R, Registre, Vue};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Frontiere {
    _verifie: (),
    pub port: Adresse,
    pub feuille: Adresse,
    // Intervalles CPU semi-ouverts, y compris les bits hauts de la fenêtre préchargeable.
    pub fenetres: [(u64, u64); 2],
}

// Intel 332986, §2.2.3, figure 2-3 et modèle PCIe Type 1.
// Localisation architecturale du PEG, jamais une sélection de machine ou de GPU.
// Étendre par profils de routage documentés, pas à tous les ponts de classe 0604.
pub fn peg(hote: (u32, u32), port: Adresse, id: u32, classe: u32) -> bool {
    matches!(
        (hote, port, id, classe),
        (
            (0x1910_8086, 0x0600_0007),
            (0, 0, 8),
            0x1901_8086,
            0x0604_0007
        )
    )
}

impl Frontiere {
    pub fn etablir(
        hote: (u32, u32),
        port: Adresse,
        v: &Vue,
        controle: u32,
        fs: &[Fonction],
        registre: Registre<'_>,
    ) -> R<Self> {
        if !peg(hote,port,v.ident,v.classe) || v.entete & 127 != 1
            || v.express.is_none_or(|x| x & 255 != 0x42)
            || v.commande & 2 == 0 || v.opaque.is_some() || v.irq_ambigu
            // Refuser ISA Enable, VGA Enable et Secondary Bus Reset.
            // VGA 16-bit Decode seul sélectionne une largeur de ports E/S
            // lorsque VGA Enable est actif. Il ne relaie aucune lecture MMIO.
            || controle >> 16 & 0x4c != 0
        {
            return Err("lecture CPU | pont positif non etabli");
        }
        let (primaire, b, fin) = v.pont.ok_or("lecture CPU | bus absent")?;
        if primaire != 0 || b == 0 || b != fin {
            return Err("lecture CPU | sous-arbre complexe");
        }
        let mut enfants = fs.iter().filter(|f| f.segment == port.0 && f.bus == b);
        let f = enfants.next().ok_or("lecture CPU | feuille absente")?;
        if f.devfn != 0
            || f.pont.is_some()
            || enfants.next().is_some()
            || fs
                .iter()
                .filter(|x| x.segment == port.0 && x.pont.is_some_and(|(l, h)| l <= b && b <= h))
                .map(|x| (x.segment, x.bus, x.devfn))
                .ne(core::iter::once(port))
        {
            return Err("lecture CPU | lien non unique");
        }
        let mut fenetres = [(0, 0); 2];
        for (i, slot) in fenetres.iter_mut().enumerate() {
            let (off, base, Some(n)) = v.spans[2 + i].ok_or("lecture CPU | fenetre absente")?
            else {
                return Err("lecture CPU | taille absente");
            };
            let z = base
                .checked_add(n)
                .filter(|_| n != 0)
                .ok_or("lecture CPU | borne")?;
            let mut titres = registre
                .plages()
                .filter(|p| p.titulaire == port && p.registre == off);
            let t = titres.next().ok_or("lecture CPU | titre absent")?;
            if titres.next().is_some()
                || t.source != 4
                || (t.cpu, t.bus, t.n) != (base, base, n)
                || registre
                    .plages()
                    .filter(|p| p.source == 0 && p.cpu <= base && p.cpu + p.n >= z)
                    .count()
                    != 1
                || registre.plages().any(|p| {
                    p.cpu != p.bus
                        || (p.touche(base, z)
                            && match p.source {
                                0 => p.cpu > base || p.cpu + p.n < z,
                                4 => p.titulaire != port || p.registre != off,
                                1 => {
                                    p.titulaire != (port.0, b, f.devfn)
                                        || p.cpu < base
                                        || p.cpu + p.n > z
                                }
                                _ => true,
                            })
                })
            {
                return Err("lecture CPU | traduction ou titulaire concurrent");
            }
            *slot = (base, z);
        }
        let limite = Self {
            _verifie: (),
            port,
            feuille: (port.0, b, f.devfn),
            fenetres,
        };
        if registre
            .plages()
            .filter(|p| p.source != 0 && p.titulaire == limite.feuille)
            .any(|p| {
                p.source != 1
                    || !fenetres
                        .iter()
                        .any(|&(a, z)| a <= p.cpu && p.cpu + p.n <= z)
            })
        {
            return Err("lecture CPU | BAR hors lien");
        }
        Ok(limite)
    }

    pub(super) fn couvre(self, a: Option<Adresse>, v: &Vue) -> bool {
        Some(self.feuille) == a
            && v.entete == 0
            && v.pont.is_none()
            && v.express
                .is_some_and(|x| matches!(x & 255, 1 | 2 | 0x11 | 0x12))
    }

    pub fn exclure(self, base: u64, n: u64) -> R<()> {
        let fin = base
            .checked_add(n)
            .filter(|_| n != 0)
            .ok_or("lecture CPU | fin invalide")?;
        if base < 0x100000 || self.fenetres.iter().any(|&(b, z)| base < z && b < fin) {
            return Err("lecture CPU | cible accessible en aval");
        }
        Ok(())
    }
}
