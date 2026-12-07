# SPDX-License-Identifier: MIT
"""Même BAR observé sur 9ea4c34f, avec ou sans un titre simulé de ce démarrage."""
import argparse
from pathlib import Path
from comparer_vsec import comparer

BASE="7519a84198d2c2dd4ed4d68bd4187e4afd8c27bc"
ESSAI=r"""
extern crate alloc;
mod rapport;
use rapport::{Fonction,natives::*};
use std::cell::Cell;
fn main() {
    let lignes=include_str!("dynabook.pci");
    let mots=|prefixe:&str|lignes.lines().find(|s|s.starts_with(prefixe)).unwrap()
        [prefixe.len()..].split_whitespace().map(|x|u64::from_str_radix(x,16).unwrap()).collect::<Vec<_>>();
    let mut p=[0u32;1024];
    for (i,x) in mots("qr 0000:00:15.0 ").iter().enumerate(){p[i]=*x as u32;}
    let titre=mots("efi 0000:00:15.0 0 ");
    let racine=lignes.lines().filter(|s|s.starts_with("racine ")).map(|s|{
        let v:Vec<_>=s.split_whitespace().skip(1).map(|x|u64::from_str_radix(x,16).unwrap()).collect();
        (v[0],v[1])
    }).find(|&(b,n)|b<=titre[0] && titre[0]+titre[1]<=b+n).unwrap();
    assert_eq!((p[0],p[3]>>16&255),(0xa0e88086,0x80));
    let f=Fonction{segment:0,bus:0,devfn:168,ident:p[0],classe:p[2],pont:None,pcie:None,config_eth:None};
    p[4]=4;p[5]=0;
    p[32]=0x39001;p[36]=0xf0140009;p[38]=0x2101;p[39]=0x24c1; // compléments synthétiques
    let mut t=vec![];
    let mut ex=vec![];
    for (b,n,fin) in [(racine.0,racine.1,[0,0,0,0,0,4,0,0]),(titre[0],titre[1],[0,0,0,168,1,1,16,0])] {
        t.extend(b.to_le_bytes());t.extend(b.to_le_bytes());t.extend(n.to_le_bytes());t.extend(fin);
        ex.extend(b.to_le_bytes());ex.extend(n.to_le_bytes());
    }
    for (cmd,k) in [(4,2),(6,2),(4,1)] {
        p[1]=0x100000|cmd;
        let r=Registre::lire(&t[..32*k],&ex[..16*k],&[],&[f]).unwrap();
        let resultat=explorer(&[(0,0,0)],r,&[f],|a|{
            if a.2!=168 {return Ok(None);}
            observer_attribue(|o|p[o/4],|_,_|{},Some(Some(&f)),&Cell::new(None),Some((a,r)),&Cell::new(None))
        });
        let verdict=match resultat {
            Ok(b)=>{assert_eq!(b.incertitudes,1);assert!(r.exclure(titre[0],titre[1]).is_err());"CPU seul | exclusion conservee"},
            Err(e)=>e
        };
        println!("simulation CMD={cmd:04x} titre={} {verdict}",k==2);
        assert_eq!(verdict,if cfg!(ancien) {"BAR memoire non assigne"}
            else if cmd==6 {"BAR sans base | MSE actif"}
            else if k==1 {"BAR sans base | titre EFI absent"}
            else {"CPU seul | exclusion conservee"});
    }
}
"""

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("parent",type=Path)
    comparer(p.parse_args().parent,BASE,ESSAI,("constructeur",))
