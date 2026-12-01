// SPDX-License-Identifier: MIT
//! Pilote hôte du même résolveur que le noyau. Entrée binaire privée sur stdin.
use novaos_vtd_multi::{Adresse, Fonction, Inventaire, Position, decrire_localise};
use std::io::{self, Read};

fn main() {
    let mut table = Vec::new();
    io::stdin().read_to_end(&mut table).unwrap();
    let fs: Vec<_> = std::env::args()
        .skip(1)
        .map(|row| {
            let v: Vec<_> = row
                .split(',')
                .map(|s| u32::from_str_radix(s, 16).unwrap())
                .collect();
            let adresse = Adresse {
                segment: v[0].try_into().unwrap(),
                rid: v[1].try_into().unwrap(),
            };
            Fonction {
                adresse,
                titulaire: None,
                classe: v[2],
                pont: (v.len() == 5).then(|| (v[3].try_into().unwrap(), v[4].try_into().unwrap())),
            }
        })
        .collect();
    let mut pos = Position::Entete;
    match decrire_localise(&table, &fs, &mut pos) {
        Ok(v) => {
            println!("DRHD {}", v.unites.len());
            for (i, (f, u)) in fs.iter().zip(v.affectations).enumerate() {
                let rr = v
                    .reservations
                    .iter()
                    .filter(|(m, _)| m.contient(i))
                    .count();
                println!(
                    "PCI {:04x}:{:04x} U{} RMRR {}",
                    f.adresse.segment,
                    f.adresse.rid,
                    1 + v.unites.iter().position(|v| *v == u).unwrap(),
                    rr
                );
            }
        }
        Err(e) => println!("REFUS {e:?} {pos:?}"),
    }
    match Inventaire::decouvrir(&[&table], &fs) {
        Err(r) => {
            let groupe = Inventaire::decouvrir_groupes(&[&table], &fs);
            let nic = fs.iter().find(|f| f.classe == 0x020000).expect("Ethernet de la fixture");
            let refus = groupe.and_then(|g| g.groupe_dma(nic.adresse, false)).unwrap_err();
            println!("ADMISSION refus {r:?} groupe={refus:?}");
        }
        Ok(_) => panic!("Titulaire inconnu admis"),
    }
}
