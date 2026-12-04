// SPDX-License-Identifier: MIT
//! Une entrée MCFG décrit une projection de bus. Seul le producteur du
//! décodeur peut fournir le couple (segment, PCIEXBAR brut) corroboré.
//! Ce plan calcule des pages candidates. Aucun titre MMIO, DMA ou IRQ.
extern crate alloc;
use alloc::vec::Vec;

type R<T> = Result<T, &'static str>;

#[derive(Clone, Copy)]
struct Plage {
    segment: u16,
    premier: u8,
    dernier: u8,
    debut: u64,
    fin: u64,
    prouvee: bool,
}

pub struct Plan(Vec<Plage>);

impl Plan {
    pub fn nouveau(
        decodeurs: &[(u16, u64)],
        mcfg: impl Iterator<Item = (u64, u16, u8, u8)>,
    ) -> R<Self> {
        let mut routes = Vec::new();
        routes
            .try_reserve_exact(decodeurs.len())
            .map_err(|_| "memoire decodeurs")?;
        for &(seg, brut) in decodeurs {
            let (a, n) = super::ecam_decode(brut).ok_or("PCIEXBAR desactive ou invalide")?;
            let z = a.checked_add(n).ok_or("fin PCIEXBAR")?;
            if routes.iter().any(|&(_, b, f)| a < f && b < z) {
                return Err("decodeurs ECAM superposes");
            }
            routes.push((seg, a, z));
        }
        let mut plages: Vec<Plage> = Vec::new();
        for (base, segment, premier, dernier) in mcfg {
            if base == 0 || base & 0xfffff != 0 || premier > dernier {
                return Err("geometrie MCFG invalide");
            }
            // La base est celle du bus zéro, même si celui-ci est absent.
            let debut = base
                .checked_add(u64::from(premier) << 20)
                .ok_or("debut MCFG")?;
            let fin = base
                .checked_add((u64::from(dernier) + 1) << 20)
                .ok_or("fin MCFG")?;
            if plages.iter().any(|p| {
                (p.segment == segment && premier <= p.dernier && p.premier <= dernier)
                    || (debut < p.fin && p.debut < fin)
            }) {
                return Err("alias de bus ou de pages MCFG");
            }
            let mut prouvee = false;
            for &(s, b, z) in &routes {
                if s == segment && b == base && fin <= z {
                    prouvee = true;
                } else if debut < z && b < fin {
                    // Y compris les trous et la queue non annoncée du décodeur.
                    return Err("PCIEXBAR et MCFG discordants ou partages");
                }
            }
            plages.try_reserve(1).map_err(|_| "memoire MCFG")?;
            plages.push(Plage {
                segment,
                premier,
                dernier,
                debut,
                fin,
                prouvee,
            });
        }
        if plages.is_empty() {
            return Err("MCFG absente");
        }
        Ok(Self(plages))
    }

    pub fn page(&self, segment: u16, bus: u8, devfn: u8) -> R<u64> {
        let p = self
            .0
            .iter()
            .find(|p| p.segment == segment && (p.premier..=p.dernier).contains(&bus))
            .ok_or("bus hors plages MCFG")?;
        if !p.prouvee {
            return Err("segment ou plage sans decodeur corrobore");
        }
        p.debut
            .checked_add((u64::from(bus - p.premier) << 20) | (u64::from(devfn) << 12))
            .filter(|&a| a <= p.fin - 4096)
            .ok_or("page hors ECAM")
    }

    pub fn complet(&self) -> bool {
        self.0.iter().all(|p| p.prouvee)
    }

    pub fn couverture(&self, segment: u16) -> (usize, u16, u8) {
        self.0
            .iter()
            .filter(|p| p.prouvee && p.segment == segment)
            .fold((0, 0, 0), |(n, b, h), p| {
                (
                    n + 1,
                    b + u16::from(p.dernier - p.premier) + 1,
                    h.max(p.dernier),
                )
            })
    }
}
