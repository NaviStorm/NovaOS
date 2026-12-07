# SPDX-License-Identifier: MIT
"""Deux en-têtes observés, dans des pages de test identiques sur le parent et le candidat."""
import argparse
from pathlib import Path
from comparer_vsec import comparer

BASE="7d7e9ea8f082063edc24b8f81582d37e91229f7a"
ESSAI=r"""
extern crate alloc;
mod rapport;
use rapport::natives::observer;
fn main() {
    for (ident, pos, h) in [(0x19018086,0x100usize,0x14010002u32),
                            (0x00011e0f,0x150usize,0x26010002u32)] {
        for cas in ["borne","illisible","suite_inconnue","collision"] {
            // Hormis identité, déplacement et en-tête, la page est artificielle.
            let mut p=[0u32;1024];
            p[0]=ident;p[1]=1<<20;p[13]=64;p[16]=0x20010;
            if pos>0x100 {p[64]=0x15020001;}
            let i=pos/4;
            p[i]=h;
            p[i+5]=0x80000001;
            p[(h>>22) as usize]=0x10018;
            match cas {
                "illisible"=>p[i+1]=u32::MAX,
                "suite_inconnue"=>p[(h>>22) as usize]=0x1eeee,
                // Huit ressources franchissent +140. À +150, une table
                // optionnelle commence sur le prochain en-tête (+260).
                "collision" if i==64=>p[i+1]=7,
                "collision"=>p[i+4]=0x11000003,
                _=>()
            }
            let verdict=match observer(|o|p[o/4]) {
                Ok(Some(_))=>"inventaire CPU seul", Err(e)=>e, _=>panic!()
            };
            println!("simulation {ident:08x} +{pos:03x}={h:08x} {cas} {verdict}");
            let inconnu="capacite ou version PCIe non attribuee";
            if cfg!(ancien) || cas=="suite_inconnue" {assert_eq!(verdict,inconnu)}
            else if cas=="borne" {assert_eq!(verdict,"inventaire CPU seul")}
            else if cas=="illisible" {assert_eq!(verdict,"VC | mot de structure illisible")}
            else {assert!(verdict.contains("chevauche"),"{verdict}")}
        }
    }
}
"""

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("parent",type=Path)
    comparer(p.parse_args().parent,BASE,ESSAI,("constructeur","bar_passif"))
