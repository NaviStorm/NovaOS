// SPDX-License-Identifier: MIT
//! Même calcul qu'en invité, sur les seules données publiables des photos.
extern crate alloc;
#[path = "../../../boot/preparation-a8/perimetre.rs"]
mod perimetre;
use perimetre::{analyser, Fonction};
use std::io::{self, BufRead};

fn main() {
    let mut fs = Vec::new();
    let mut cibles = Vec::new();
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let v: Vec<u64> = line.split_whitespace().map(|s| s.parse().unwrap()).collect();
        let [rid, unite, bus, classe, cmd, opaque] = v[..] else { panic!() };
        let rid = u32::try_from(rid).unwrap();
        if classe >> 16 == 0x0200 || classe >> 8 == 0x0c0330 {
            cibles.push(rid);
        }
        fs.push(Fonction {
            rid,
            unite,
            pont: (classe >> 16 == 0x0604).then(|| {
                assert_eq!(bus as u8, (rid >> 8) as u8);
                ((bus >> 8) as u8, (bus >> 16) as u8)
            }),
            commande: Some(u16::try_from(cmd).unwrap()),
            opaque: opaque != 0,
            stockage: classe >> 24 == 1,
            // Aucune coupure démontrée. RMRR non projetées, toutes les
            // fonctions traitées comme réservées, aucun décompte publié.
            acs: None,
            rmrr: true,
        });
    }
    assert!(!cibles.is_empty());
    for rid in cibles {
        let p = analyser(&fs, rid, &[], &[]).unwrap();
        assert_eq!(p.membres, fs.iter().map(|f| f.rid).collect::<Vec<_>>());
        assert!(p.stockage_unite > 0);
        println!("RID {rid:08x} amont {:?} groupe {} BME {} opaques {} DRHD {} stockage {}",
            p.amont.map(|r| format!("{r:08x}")), p.membres.len(), p.actifs_ou_inconnus,
            p.opaques, p.meme_unite, p.stockage_unite);
    }
}
