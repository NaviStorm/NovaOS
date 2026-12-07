// SPDX-License-Identifier: MIT
//! Une seule observation pendant un gel exclusif. Aucun constructeur depuis
//! la carte PI, une adresse de handle, un rapport ou une donnée Ring 3.
use super::*;

#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) struct Epoque {
    pub boot: [u8; 32],
    pub generation: u64,
    pub cle_efi: usize,
    pub producteur: [u8; 32],
}
#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) struct Enfant {
    pub racine: (u64, u64),
    pub bar: (u64, u64),
    pub adresse: (u16, u8, u8),
    pub ident: u32,
    pub classe: u32,
}
pub(crate) struct Etat<'a> {
    pub epoque: Epoque,
    pub carte: &'a [u8],
    pub pas: usize,
    pub enfant: Enfant,
    pub concurrents: &'a [(u64, u64)],
}
pub(crate) struct Gel<'a> {
    titre: Option<Etat<'a>>,
    courant: &'a dyn Fn() -> Releve<Epoque>,
    natif: Option<&'a dyn Fn(Protection, Enfant) -> Releve<Epoque>>,
}
// Le courtier natif peut établir lui-même la fin des droits concurrents.
// Chaque source de preuve doit porter le même domaine, la même carte finale
// et la même époque non réutilisable. Aucune entrée de ce type en espace utilisateur.
#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) enum Protection {
    SortieServices,
    FinProducteurBoot,
    AgentsPersistantsExclus,
    MemoireContinue,
    RouteEtCacheExclusifs,
}
impl<'a> Gel<'a> {
    /// # Safety
    /// Réservé à l'autorité noyau après ExitBootServices réussi. Elle détient
    /// le verrou de l'arbre natif et l'exclusion matérielle en continu, connaît
    /// la destination du titre PI et distingue Boot Services de Runtime/SMM/ME.
    /// Toute perte même transitoire invalide définitivement la génération.
    /// Un handle, TES, BME ou une nouvelle photographie ne satisfont pas ce contrat.
    unsafe fn reprendre(
        titre: Etat<'a>,
        courant: &'a dyn Fn() -> Releve<Epoque>,
        preuve: &'a dyn Fn(Protection, Enfant) -> Releve<Epoque>,
    ) -> Self {
        Self {
            titre: Some(titre),
            courant,
            natif: Some(preuve),
        }
    }
}
impl<'a> Gel<'a> {
    /// # Safety
    /// L'autorité de plateforme identifie indépendamment le producteur du pont,
    /// authentifie sa délégation exclusive au BSP pour les seuls mots MAC, lie
    /// l'époque au dernier ExitBootServices réussi et consomme le titre une fois.
    /// Elle gèle carte, détenteurs, cache et route pendant TOUT l'emprunt, IRQ
    /// comprises. Une interruption invalide définitivement la génération.
    /// Aucun fournisseur physique tant que ce contrat ne peut être établi.
    pub(crate) unsafe fn recevoir(
        titre: Etat<'a>,
        courant: &'a dyn Fn() -> Releve<Epoque>,
    ) -> Self {
        Self {
            titre: Some(titre),
            courant,
            natif: None,
        }
    }
}
// Filtre d'exclusion structurel uniquement. Aucun droit de mapper une page.
pub(in super::super) struct Parent {
    pub(in super::super) enfant: Enfant,
    pub(in super::super) index: usize,
}
// Un seul mappeur BSP. Sérialiser aussi les demandes natives disjointes.
// Ne jamais attendre sous gel. Une génération prise est brûlée même sur erreur.
struct Serie {
    occupe: core::sync::atomic::AtomicBool,
    derniere: core::sync::atomic::AtomicU64,
}
impl Serie {
    const fn nouvelle() -> Self {
        Self {
            occupe: core::sync::atomic::AtomicBool::new(false),
            derniere: core::sync::atomic::AtomicU64::new(0),
        }
    }
    fn prendre(&self, g: u64) -> Releve<Emprunt<'_>> {
        use core::sync::atomic::Ordering::*;
        self.occupe
            .compare_exchange(false, true, Acquire, Relaxed)
            .map_err(|_| "courtier deja occupe")?;
        let bail = Emprunt(self);
        if g <= self.derniere.load(Relaxed) {
            return Err("generation native rejouee");
        }
        self.derniere.store(g, Relaxed);
        Ok(bail)
    }
}
struct Emprunt<'a>(&'a Serie);
impl Drop for Emprunt<'_> {
    fn drop(&mut self) {
        self.0
            .occupe
            .store(false, core::sync::atomic::Ordering::Release)
    }
}
static SERIE: Serie = Serie::nouvelle();
#[test]
fn aucune_attente_ni_reutilisation() {
    let s = Serie::nouvelle();
    let a = s.prendre(1).unwrap();
    assert!(s.prendre(2).is_err());
    drop(a);
    assert!(s.prendre(1).is_err());
    drop(s.prendre(u64::MAX).unwrap());
    assert!(s.prendre(0).is_err());
}
pub(in super::super) struct Lecture<'a> {
    _serie: Option<Emprunt<'static>>,
    enfant: Enfant,
    epoque: Epoque,
    titre: Etat<'a>,
    courant: &'a dyn Fn() -> Releve<Epoque>,
    natif: Option<&'a dyn Fn(Protection, Enfant) -> Releve<Epoque>>,
}
impl Lecture<'_> {
    pub(super) fn natif(&self) -> bool {
        self.natif.is_some()
    }
    pub(in super::super) fn verifier(&self, o: &Observation<'_>) -> Releve<()> {
        let t = &self.titre;
        if self.epoque != (self.courant)()?
            || t.epoque != self.epoque
            || t.enfant != self.enfant
            || t.carte != o.carte
            || t.pas != o.pas
        {
            return Err("delegation ou carte EFI changee");
        }
        if let Some(verifier) = self.natif {
            for condition in [
                Protection::SortieServices,
                Protection::FinProducteurBoot,
                Protection::AgentsPersistantsExclus,
                Protection::MemoireContinue,
                Protection::RouteEtCacheExclusifs,
            ] {
                if verifier(condition, self.enfant)? != self.epoque {
                    return Err("preuve native perimee");
                }
            }
            if (self.courant)()? != self.epoque {
                return Err("gel natif interrompu");
            }
        }
        let (b, n) = self.enfant.bar;
        for &(p, l) in t.concurrents {
            let z = p.checked_add(l).ok_or("fin titre concurrent")?;
            if l == 0 || (p < b + n && b < z) {
                return Err("titre concurrent");
            }
        }
        Ok(())
    }
}
pub(super) fn parent(o: &Observation<'_>, enfant: Enfant) -> Releve<Parent> {
    let r = o.ressources.ok_or("PI absent")?;
    let (b, n) = enfant.bar;
    let (p, l) = enfant.racine;
    let z = b.checked_add(n).ok_or("fin enfant")?;
    if (p | l | b | n) % PAGE != 0 || n == 0 || p > b || p.checked_add(l).is_none_or(|fin| fin < z)
    {
        return Err("couverture du BAR");
    }
    let mut index = None;
    for (i, (x, y)) in apertures::plages(r.interdits).enumerate() {
        if x >= z || x.checked_add(y).ok_or("fin PI")? <= b {
            continue;
        }
        let f = r.fait(i).ok_or("titre PI absent")?;
        if index.replace(i).is_some()
            || (x, y) != enfant.racine
            || (f.base, f.taille) != (x, y)
            || f.genre != 3
            || f.titulaire != 4097
            || f.attributs != 1
            || f.capacites & 1 == 0
        {
            return Err("parent PI ambigu, inconnu ou non UC");
        }
    }
    if apertures::plages(r.plateforme).any(|(x, y)| x < z && x.saturating_add(y) > b) {
        return Err("enfant aussi annonce libre");
    }
    let index = index.ok_or("parent PI absent")?;

    Ok(Parent { enfant, index })
}

// Le courtier consomme le gel avant toute vérification susceptible d'échouer.
// Le titre n'existe qu'après vérification de toute l'étendue sous ce même gel.
pub(super) fn instruire<'a>(
    o: &Observation<'_>,
    enfant: Enfant,
    gel: Option<&mut Gel<'a>>,
    verifier_pages: impl FnOnce(&Parent, Option<&Lecture<'_>>) -> Releve<()>,
) -> Releve<Lecture<'a>> {
    let donnees = gel
        .map(|g| {
            Ok((
                g.titre.take().ok_or("delegation deja consommee")?,
                g.courant,
                g.natif,
            ))
        })
        .transpose()?;
    let parent = parent(o, enfant)?;
    let Some((delegation, courant, natif)) = donnees else {
        verifier_pages(&parent, None)?;
        return Err("gel absent | continuite DMA et agents persistants non prouves");
    };
    let epoque = courant()?;
    if epoque.boot == [0; 32] || epoque.producteur == [0; 32] || epoque.generation == 0 {
        return Err("proprietaire ou incarnation inconnus");
    }
    if natif.is_some() {
        let sortie = o
            .traces
            .sortie
            .as_ref()
            .ok_or("sortie Boot absente")?
            .as_ref()
            .map_err(|e| *e)?;
        if sortie.cle != epoque.cle_efi {
            return Err("cle finale EBS divergente");
        }
    }
    let titre = Lecture {
        _serie: natif
            .map(|_| SERIE.prendre(epoque.generation))
            .transpose()?,
        enfant,
        epoque,
        titre: delegation,
        courant,
        natif,
    };
    titre.verifier(o)?;
    verifier_pages(&parent, Some(&titre))?;
    titre.verifier(o)?;
    Ok(titre)
}

// Le producteur du gel ne fournit ni géométrie, ni carte, ni titre OEM.
// L'arbre et la carte employés sont ceux du courtier pendant cet emprunt.
// Le producteur doit rester vivant pendant toute la lecture.
pub(crate) struct Autorite<'a> {
    epoque: Epoque,
    concurrents: &'a [(u64, u64)],
    courant: &'a dyn Fn() -> Releve<Epoque>,
    preuve: &'a dyn Fn(Protection, Enfant) -> Releve<Epoque>,
}
impl<'a> Autorite<'a> {
    /// # Safety
    /// Le noyau possède le gel matériel et la liste complète des concurrents.
    /// Même contrat de continuité que Gel::reprendre. Aucun constructeur IPC.
    pub(crate) unsafe fn detenue(
        epoque: Epoque,
        concurrents: &'a [(u64, u64)],
        courant: &'a dyn Fn() -> Releve<Epoque>,
        preuve: &'a dyn Fn(Protection, Enfant) -> Releve<Epoque>,
    ) -> Self {
        Self {
            epoque,
            concurrents,
            courant,
            preuve,
        }
    }
    pub(super) fn lier(self, o: &'a Observation<'_>, enfant: Enfant) -> Gel<'a> {
        let t = Etat {
            epoque: self.epoque,
            carte: o.carte,
            pas: o.pas,
            enfant,
            concurrents: self.concurrents,
        };
        // Le déplacement consomme cette autorité. instruire vérifie la clé et
        // la provenance, puis réinterroge toutes les barrières à chaque accès.
        unsafe { Gel::reprendre(t, self.courant, self.preuve) }
    }
}
