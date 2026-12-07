# SPDX-License-Identifier: MIT
"""Contre-épreuve différentielle. Trois causes synthétiques, aucun accès matériel."""
from pathlib import Path
from dependances_pci import lecteur
import subprocess
import sys
import tempfile

A = Path(__file__).resolve().parent
OS = A.parents[2]
BASE = "274f685d355df05b049acda218f7fb688557c4cf"
ESSAI = r"""
extern crate alloc;
mod rapport;
use rapport::natives::*;
fn main(){
    for multi in [false,true] {
        for (off,mot,regle) in [(16,6,"type memoire BAR reserve 11"),
            (36,4,"BAR64 sans mot haut dans entete"),(24,0x100002,"BAR sous 1 Mio hors plage")]{
            let mut voisin=false;
            let r=decouvrir(&[(0,0,0)],|(_,_,d)|{
                voisin|=d==1;
                observer(|o|match (d,o){
                    (0,0)=>0x9a148086,(0,8)=>0x06000001,(0,12) if multi=>0x800000,
                    (1,0)=>0xabcd1234,(1,p) if p==off=>mot,
                    (0|1,_)=>0,_=>u32::MAX
                })
            },|_,_|Ok(()));
            let message=r.as_ref().map_or_else(|e|*e,|b|{assert_eq!(b.fonctions,1);"OK"});
            println!("synthetique multi={multi} +{off:02x}={mot:08x} page_1={voisin} {message}");
            assert_eq!(voisin,cfg!(ancien)||multi);
            assert_eq!(message,if cfg!(ancien){"type BAR ambigu"}else if multi{regle}else{"OK"});
        }
    }
}
"""

def comparer(parent):
    parent=parent.resolve(strict=True)
    if not parent.is_relative_to((OS.parent/"OS-build").resolve(strict=True)):
        raise ValueError("Utiliser OS-build")
    for ancien in (True,False):
        with tempfile.TemporaryDirectory(dir=parent) as temp:
            t=lecteur(temp, not ancien)
            for nom in (() if ancien else ("lecture_cpu","sriov_passif","constructeur","bar_passif","canaux","extensions")) + ("apertures","decodeurs","ecam_passif","geometrie_ecam","photo_decodeurs","rapport","ressources_natives"):
                p=A/(nom+".rs")
                (t/p.name).write_bytes(subprocess.check_output(
                    ["git","show",BASE+":"+str(p.relative_to(OS))],cwd=OS) if ancien else p.read_bytes())
            (t/"main.rs").write_text(ESSAI)
            print(BASE if ancien else "candidat",flush=True)
            subprocess.run(["rustup","run","stable","rustc","--edition","2024","-Awarnings",
                            *(["--cfg","ancien"] if ancien else []),"main.rs"],cwd=t,check=True)
            subprocess.run([t/"main"],check=True)

if __name__=="__main__":
    comparer(Path(sys.argv[1]))
