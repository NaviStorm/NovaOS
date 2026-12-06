# SPDX-License-Identifier: MIT
"""Même entrée pour le lecteur de dce5dc0e et son successeur. Aucun périphérique."""
from pathlib import Path
from dependances_pci import lecteur
import subprocess
import sys
import tempfile

A = Path(__file__).resolve().parent
OS = A.parents[2]
BASE = "347973937893df88aa15a07e3b4381e91451c3b0"
ESSAI = r"""
extern crate alloc;
mod rapport;
use rapport::natives::*;
use std::cell::Cell;

fn main() {
    let mut page = [0u32;1024];
    let ligne = include_str!("dynabook.pci").lines()
        .find(|s|s.starts_with("qr 0000:00:02.0 ")).unwrap();
    for (i,s) in ligne.split_whitespace().skip(2).enumerate(){
        page[i]=u32::from_str_radix(s,16).unwrap();
    }
    assert_eq!(page[0],0x9a498086);
    // Liens synthétiques. L'offset final et son en-tête sont observés.
    page[0x40/4]=0x20010;
    page[0x100/4]=0x32010001;
    page[0x320/4]=0x00010010;
    for cas in ["illisible","inactif","arme","inconnu"] {
        page[0x324/4..0x360/4].fill(0);
        page[0x320/4]=if cas=="inconnu" {0x10123} else {0x10010};
        page[0x32c/4]=0x40004;
        page[0x338/4]=0x12340000;
        page[0x33c/4]=1;
        page[0x328/4]=match cas {"illisible"=>u32::MAX,"arme"=>8,_=>0};
        let vu=Cell::new(false);
        let corps=Cell::new(false);
        let r=observer(|p|{
            if p==0x320 {vu.set(true);}
            if (0x324..0x360).contains(&p) {corps.set(true);}
            page[p/4]
        });
        let verdict=match r {Ok(Some(_))=>"lecture PCI seule",Err(e)=>e,_=>panic!()};
        let attendu=if cfg!(ancien) {
            if cas=="inconnu" {"lecture PCI seule"} else {"decodeur PCIe non borne"}
        } else {
            match cas {
                "illisible"=>"SR-IOV illisible ou entete changee",
                "inactif"=>"lecture PCI seule",
                "arme"=>"VF MSE arme sans VF Enable",
                _=>"capacite ou version PCIe non attribuee"
            }
        };
        assert!(vu.get());
        assert_eq!(corps.get(),!cfg!(ancien) && cas!="inconnu");
        assert_eq!(verdict,attendu);
        println!("simulation {cas} corps={} {verdict}",corps.get());
    }
}
"""

def comparer(parent):
    parent = parent.resolve(strict=True)
    if not parent.is_relative_to((OS.parent/"OS-build").resolve(strict=True)):
        raise ValueError("Utiliser OS-build")
    modules = ("apertures","decodeurs","ecam_passif","geometrie_ecam","photo_decodeurs",
               "rapport","ressources_natives")
    for ancien in (True,False):
        with tempfile.TemporaryDirectory(dir=parent) as temp:
            t=lecteur(temp, not ancien)
            for nom in modules + (() if ancien else ("lecture_cpu","sriov_passif","constructeur","bar_passif","canaux","extensions")):
                p=A/(nom+".rs")
                (t/p.name).write_bytes(subprocess.check_output(
                    ["git","show",BASE+":"+str(p.relative_to(OS))],cwd=OS) if ancien else p.read_bytes())
            (t/"dynabook.pci").write_bytes((A/"rejeu_bar/dynabook.pci").read_bytes())
            (t/"main.rs").write_text(ESSAI)
            print(BASE if ancien else "candidat",flush=True)
            subprocess.run(["rustup","run","stable","rustc","--edition","2024","-Awarnings",
                            *(["--cfg","ancien"] if ancien else []),"main.rs"],cwd=t,check=True)
            subprocess.run([t/"main"],check=True)

if __name__=="__main__":
    comparer(Path(sys.argv[1]))
