# SPDX-License-Identifier: MIT
"""Même entrée sur le parent et le candidat. Cas DevIdle initial et variantes synthétiques."""
import argparse
from pathlib import Path
from dependances_pci import lecteur
import subprocess
import tempfile

A=Path(__file__).resolve().parent
OS=A.parents[2]
BASE="d99c9eab2f9b1c64e3fafce61d0261bf3ab8188a"
ESSAI=r"""
extern crate alloc;
mod rapport;
use rapport::{Fonction,natives::*};
use std::cell::Cell;
fn main() {
    let mut p=[0u32;1024];
    let lignes=include_str!("dynabook.pci");
    let qr=lignes.lines().find(|s|s.starts_with("qr 0000:00:14.3 ")).unwrap();
    for (i,s) in qr.split_whitespace().skip(2).enumerate() {
        p[i]=u32::from_str_radix(s,16).unwrap();
    }
    let f=Fonction{segment:0,bus:0,devfn:163,ident:p[0],classe:p[2],pont:None,pcie:None,config_eth:None};
    let efi=lignes.lines().find(|s|s.starts_with("efi 0000:00:14.3 0 ")).unwrap();
    let t:Vec<_>=efi.split_whitespace().skip(3).map(|s|u64::from_str_radix(s,16).unwrap()).collect();
    let mut titre=[0u8;32];
    for (o,n) in [(0,t[0]),(8,t[0]),(16,t[1])] {titre[o..o+8].copy_from_slice(&n.to_le_bytes());}
    titre[27..31].copy_from_slice(&[163,1,1,16]);
    let mut ex=[0;16];
    ex[..8].copy_from_slice(&titre[..8]);ex[8..].copy_from_slice(&titre[16..24]);
    let reg=Registre::lire(&titre,&ex,&[],&[f]).unwrap();
    p[(p[13]&255) as usize/4]=0x20010; // liens synthétiques
    p[64]=0x16410001;
    p[0x164/4]=0x0001000b;
    for (cas,id,ptr) in [("absent",0x01400010,u32::MAX),("documente",0x01400010,0x31800001),
                         ("autre_bar",0x01400010,0x31800003),("inconnu",0x01400011,0x31800001)] {
        p[0x168/4]=id;
        p[0x170/4]=ptr;p[0x174/4]=0x800; // mots de corps simulés
        let n=Cell::new(0);
        let r=observer_attribue(|o| {
            if (0x16c..=0x174).contains(&o) {n.set(n.get()+1);}
            p[o/4]
        },|_,_|{},Some(Some(&f)),&Cell::new(None),Some(((0,0,163),reg)),&Cell::new(None));
        let verdict=match r {Ok(Some(_))=>"inventaire seulement",Err(e)=>e,_=>panic!()};
        println!("simulation {cas} lectures_corps={} {verdict}",n.get());
        assert_eq!(verdict,if cfg!(ancien) {"VSEC 000b | decodeur constructeur inconnu"} else {
            match cas {"absent"=>"DevIdle illisible","documente"=>"inventaire seulement",
                       "autre_bar"=>"DevIdle hors BAR0",_=>"VSEC 000b | profil constructeur inconnu"}
        });
    }
}
"""

def rejouer(parent, base, essai, modules, options=()):
    """Compiler exactement un lecteur isolé. None désigne les fichiers de travail."""
    parent=parent.resolve(strict=True)
    if not parent.is_relative_to((OS.parent/"OS-build").resolve(strict=True)):
        raise ValueError("Utiliser OS-build")
    communs=("apertures","decodeurs","ecam_passif","geometrie_ecam","photo_decodeurs",
             "rapport","ressources_natives","sriov_passif")
    def contenu(p):
        return subprocess.check_output(["git","show",base+":"+str(p.relative_to(OS))],cwd=OS) if base else p.read_bytes()
    with tempfile.TemporaryDirectory(dir=parent) as temp:
        t=lecteur(temp, not base)
        for nom in communs+modules:
            p=A/(nom+".rs")
            (t/p.name).write_bytes(contenu(p))
        # Prendre aussi les dépendances de la révision examinée.
        if "pub mod lecture_cpu;" in (t/"ressources_natives.rs").read_text():
            (t/"lecture_cpu.rs").write_bytes(contenu(A/"lecture_cpu.rs"))
        # Entrée de test commune aux trois lecteurs, y compris quand un
        # ancien lecteur précède la collecte de la projection Dynabook.
        (t/"dynabook.pci").write_bytes((A/"rejeu_bar/dynabook.pci").read_bytes())
        (t/"main.rs").write_text(essai)
        print(base or "candidat",flush=True)
        subprocess.run(["rustup","run","stable","rustc","--edition","2024","-Awarnings",
                        *options,"main.rs"],cwd=t,check=True)
        subprocess.run([t/"main"],check=True)


def comparer(parent, base=BASE, essai=ESSAI, modules_avant=()):
    rejouer(parent,base,essai,modules_avant,("--cfg","ancien"))
    rejouer(parent,None,essai,("constructeur","bar_passif","canaux","extensions"))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("parent",type=Path)
    comparer(p.parse_args().parent)
