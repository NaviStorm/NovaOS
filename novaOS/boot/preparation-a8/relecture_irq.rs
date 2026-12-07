// SPDX-License-Identifier: MIT
//! Relecture indépendante du registre des routes et de la table observée en 6F.1.
#[path = "../../kernel/src/hardware/physical_dma/interruptions.rs"]
mod interruptions;
use interruptions::{Route, TableIrq};
use std::fs;

fn main() {
    let fichier = std::env::args_os().nth(1).unwrap();
    let raw = fs::read(fichier).unwrap();
    // Huit jalons, deux ordres de retrait. Le profil laboratoire 6F.1 livre
    // les vecteurs 0x54 et 0x51 à l'APIC 0 avec validation du RID complet.
    let stride = 4 + 8 + 8 + 2 + 256;
    assert_eq!(raw.len(), 8 * stride);
    for (i, p) in raw.chunks_exact(stride).enumerate() {
        let gsts = u32::from_le_bytes(p[..4].try_into().unwrap());
        let irta = u64::from_le_bytes(p[4..12].try_into().unwrap());
        let cadre = u64::from_le_bytes(p[12..20].try_into().unwrap());
        let masque = [1, 3, 1, 0, 1, 3, 2, 0][i];
        let mut routes = Vec::new();
        if masque & 1 != 0 {
            routes.push(Route {
                index: 5,
                rid: p[20].into(),
                vecteur: 0x54,
                destination: 0,
            });
        }
        if masque & 2 != 0 {
            routes.push(Route {
                index: 4,
                rid: p[21].into(),
                vecteur: 0x51,
                destination: 0,
            });
        }
        let image = &p[22..];
        let comparer = |gsts, irta, cadre, octets: &[u8], routes: &[Route]| {
            TableIrq {
                gsts,
                irta,
                cadre,
                octets,
                routes,
            }
            .verifier(48)
        };
        assert!(comparer(gsts, irta, cadre, image, &routes));
        assert!(!comparer(gsts & !(1 << 25), irta, cadre, image, &routes));
        assert!(!comparer(gsts, irta ^ 2048, cadre, image, &routes));
        assert!(!comparer(gsts, irta, cadre + 4096, image, &routes));
        assert!(!comparer(gsts, irta, cadre, &image[..240], &routes));
        let mut autre = image.to_vec();
        autre[0] = 1;
        assert!(!comparer(gsts, irta, cadre, &autre, &routes));
        if let Some(first) = routes.first().copied() {
            for bit in [0, 2, 4, 16, 32, 63, 64, 80, 82] {
                let mut faux = image.to_vec();
                faux[16 * usize::from(first.index) + bit / 8] ^= 1 << (bit % 8);
                assert!(!comparer(gsts, irta, cadre, &faux, &routes));
            }
            routes.push(Route { index: 0, ..first });
            assert!(!comparer(gsts, irta, cadre, image, &routes));
        }
    }
    println!(
        "IRTE 6F.1 : 8 instantanés, deux ordres de retrait, route survivante vérifiée. Refus du mauvais RID, vecteur, APIC, mode, pointeur et route supplémentaire."
    );
}
