# SPDX-License-Identifier: MIT
"""Comparer quatre lecteurs sur les relevés DPC/VSEC et un VC simulé."""
import argparse
from pathlib import Path
from comparer_vsec import rejouer

MAIN="7d7e9ea8f082063edc24b8f81582d37e91229f7a"
VC="61d670d58c987299f46c60a3a77d2fa420d4f82d"
DPC="d1ec5e0ba0f03c8a79565561649b57f4fe660de6"
ESSAI=r"""
extern crate alloc;
mod rapport;
use rapport::natives::observer;
fn essai(cas:&str, p:[u32;1024]) {
    let compte=core::cell::Cell::new(0usize);
    let r=observer(|o|{
        assert!(o<4096 && o%4==0);
        if cas=="9a23" || cas=="9a25" {
            assert!(o<=0xa04);
            if o==0xa04 {compte.set(compte.get()+1);}
        }
        if cas=="139b" {assert!(o<=0x604);}
        p[o/4]
    });
    let verdict=match r {Ok(Some(_))=>"local", Err(e)=>e, _=>panic!()};
    println!("simulation {cas} lectures_a04={} {verdict}",compte.get());
}
fn main(){
    let mut p=[0u32;1024];
    p[1]=1<<20;p[13]=64;
    p[0]=0x9a238086;p[2]=0x06040001;p[3]=0x810000;p[16]=0x420010;
    p[64]=0xa0010003;p[640]=0x0001001d;p[641]=0x00000020;
    essai("9a23",p);
    p[0]=0x9a258086;p[16]=0x01420010;
    essai("9a25",p);
    p[0]=0x139b10de;p[2]=0x030200a2;p[3]=0;p[16]=0x20010;
    p[64]=0x60010003;p[384]=0x9001000b;p[385]=0x02410001;
    essai("139b",p);
    // Fonction distincte. Seul l'en-tête VC à +150 a été observé.
    p[0]=0x00011e0f;p[2]=0x01080200;p[64]=0x15020001;
    p[0x150/4]=0x26010002;p[0x164/4]=0x80000001;p[0x260/4]=0x10018;
    essai("VC",p);
}
"""


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("parent",type=Path)
    parent=cli.parse_args().parent
    for arch in ("aarch64","x86_64"):
        print(arch,flush=True)
        for ref in (MAIN,VC,DPC,None):
            modules=("constructeur","bar_passif")+(() if ref==MAIN else ("canaux","extensions"))
            rejouer(parent,ref,ESSAI,modules,("--target",arch+"-apple-darwin"))
