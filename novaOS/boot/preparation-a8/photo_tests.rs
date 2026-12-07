// SPDX-License-Identifier: MIT
#[path = "apertures.rs"]
mod apertures;
#[path = "decodeurs.rs"]
mod decodeurs;
#[path = "photo_decodeurs.rs"]
mod photo;
use decodeurs::{Famille, Portee};
use photo::Photo;

#[test]
fn familles_et_decisions() {
    for f in [Famille::Skylake, Famille::TigerLake] {
        let mut p = Photo::default();
        for i in 0..f.offsets().len() {
            for passage in &mut p.vt {
                passage[i] = Some(0x10001 + i as u64 * 4096);
            }
        }
        let mut lignes = Vec::new();
        p.tableau(Some(f), |s| lignes.push(s.to_string()));
        assert_eq!(
            lignes.iter().filter(|s| s.ends_with(" actif")).count(),
            f.offsets().len()
        );
        assert!(
            p.unite(0x10000, Portee::Graphique, Ok(()))
                .contains("accord oui | exclusions OK | ATTRIBUE")
        );
        assert!(
            p.unite(0x10000, Portee::Defaut, Err("BAR"))
                .ends_with("accord non | exclusions non validees | REFUS BAR")
        );
        if f == Famille::TigerLake {
            assert!(
                p.unite(0x16000, Portee::Thunderbolt(3), Ok(()))
                    .contains("iTBT3 accord oui")
            );
        }
    }
}

#[test]
fn partiel_instable_et_inactif() {
    let mut p = Photo::default();
    p.vt[0][0] = Some(1);
    p.vt[1][0] = Some(0);
    p.vt[0][1] = Some(0);
    let mut lignes = Vec::new();
    p.tableau(Some(Famille::TigerLake), |s| lignes.push(s.to_string()));
    assert!(lignes.iter().any(|s| s.contains("INSTABLE")));
    assert!(lignes.iter().any(|s| s.contains("non confirme")));
    assert!(
        lignes
            .iter()
            .any(|s| s.contains("iTBT3") && s.contains("non lu"))
    );
    p.vt[1][1] = Some(0);
    lignes.clear();
    p.tableau(Some(Famille::Skylake), |s| lignes.push(s.to_string()));
    assert!(lignes.iter().any(|s| s.ends_with("stable inactif")));
}
