// SPDX-License-Identifier: MIT
//! Exclusivement dans une extraction de laboratoire. Les données du PEG
//! viennent de RAM. Chaque lecture paie réellement un aller-retour protégé
//! sur le pont Q35 attribué par le même noyau. Aucun accès au GPU simulé.
use super::*;
use decodeurs::Portee::*;
include!("fixture.rs");

pub(super) fn lire<T>(
    reel: &Observation<'_>,
    pont: &Pont,
    p: u64,
    lecture: impl FnOnce(usize) -> Releve<T>,
) -> Releve<T> {
    let mut f = Some(lecture);
    let mut resultat = None;
    // Effacer le type du rappel pour couper la récursion de monomorphisation.
    emprunter(reel, pont, &mut || {
        resultat = Some(f.take().unwrap()(page(p).as_ptr() as usize));
    })?;
    let n = reel.traces.retraits.get();
    if n % 250 == 0 {
        crate::log(format_args!(
            "R05LAB retraits={n} tsc={}",
            crate::hal::timer::counter()
        ));
    }
    resultat.unwrap()
}

fn emprunter(reel: &Observation<'_>, pont: &Pont, f: &mut dyn FnMut()) -> Releve<()> {
    assert!(reel.banc.is_none());
    reel.page_chipset(pont.config, true, |_| {
        f();
        Ok(())
    })
}

#[inline(never)]
pub(crate) fn verifier(reel: &Observation<'_>, pont: &Pont) {
    assert!(pont.famille == Famille::Q35);
    let unites = CouvertureDeclaree {
        unites: UNITES.to_vec(),
        affectations: alloc::vec![],
        sources_irq: alloc::vec![],
        reservations: alloc::vec![],
    };
    let ressources = Ressources {
        pci: PCI,
        fixes: &[],
        plateforme: &[],
        pont: PONT,
        ecam_reserve: false,
        pi_complet: false,
        faits_pi: Some(&[]),
        interdits: &[],
    };
    let obs = Observation {
        banc: Some((reel, pont)),
        traces: &Traces::default(),
        carte: CARTE,
        pas: 40,
        unites: &unites,
        ecam: &[ECAM],
        ressources: Some(ressources),
        exclusions: &[],
        pairs: None,
        natif: Some(natives::Registre::lire(ORIG, PCI, &[], FS).unwrap()),
        fonctions: FS,
    };
    let debut = reel.traces.retraits.get();
    crate::log(format_args!(
        "R05LAB debut={debut} tsc={}",
        crate::hal::timer::counter()
    ));
    let h = obs.pont(FS).unwrap();
    let veto = obs.recenser(&h).err();
    crate::log(format_args!(
        "R05LAB veto={veto:?} retraits={}",
        reel.traces.retraits.get() - debut
    ));
    let d = obs.decodeurs_vtd(&h);
    let mut lot = [(0xfed91000, Err("absent")), (0xfed90000, Err("absent"))];
    obs.lot_drhd(Some(&h), d, &mut lot, |p| {
        Ok(ROLES[UNITES.iter().position(|&a| a == p).unwrap()])
    });
    for (p, r) in lot {
        crate::log(format_args!("R05LAB {p:x} {:?}", r.map(|(_, v)| v.version)));
    }
    assert!(!reel.traces.doute.get());
    crate::log(format_args!(
        "R05LAB fin={} tsc={}",
        reel.traces.retraits.get() - debut,
        crate::hal::timer::counter()
    ));
}
