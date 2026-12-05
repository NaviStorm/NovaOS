// SPDX-License-Identifier: MIT
//! Export facultatif du seul stimulus public de lecture_cpu pour le témoin Q35.
use super::*;
use std::io::Write;

pub(super) fn exporter(
    chemin: std::ffi::OsString,
    obs: &mmio::Observation<'_>,
    roles: &[Portee],
    origines: &[u8],
) {
    let mut f = std::fs::File::create_new(chemin).unwrap();
    let r = obs.ressources.unwrap();
    let e = &obs.ecam[0];
    writeln!(f, "static FS:&[Fonction]=&{:?};", obs.fonctions).unwrap();
    writeln!(f, "const ORIG:&[u8]=&{origines:?};").unwrap();
    writeln!(f, "const PCI:&[u8]=&{:?};", r.pci).unwrap();
    writeln!(f, "const CARTE:&[u8]=&{:?};", obs.carte).unwrap();
    writeln!(
        f,
        "const ECAM:Ecam=Ecam{{base:{},segment:0,first_bus:0,last_bus:{}}};",
        e.base, e.last_bus
    )
    .unwrap();
    writeln!(f, "const PONT:Option<(u64,u64)>={:?};", r.pont).unwrap();
    writeln!(f, "const UNITES:&[u64]=&{:?};", obs.unites.unites).unwrap();
    writeln!(f, "const ROLES:&[Portee]=&{roles:?};",).unwrap();
    writeln!(f, "fn page(p:u64)->&'static [u64;512] {{match p {{").unwrap();
    heap::M.with_borrow(|m| {
        for (p, mots) in &m.space.pages {
            writeln!(f, "{p}=>&{mots:?},").unwrap();
        }
    });
    writeln!(f, "_=>&[u64::MAX;512]}}}}").unwrap();
}
