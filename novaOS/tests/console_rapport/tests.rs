// SPDX-License-Identifier: MIT
#![cfg(test)]
#![allow(dead_code)]
extern crate alloc;
#[path="../../kernel/src/hardware/framebuffer.rs"]
mod framebuffer;
use framebuffer::Screen;
use framebuffer::Police as Trame;
#[path="../../kernel/src/console/rapport.rs"]
mod rapport;
use rapport::{Rapport,BUDGET};

fn couleur(shifts:[u8;3], c:[u8;3])->u32 {
    (0..3).map(|i|u32::from(c[i])<<shifts[i]).sum()
}
fn verifier(p:&[u32],stride:usize,y:usize,ch:char,cell:usize,h:usize,shifts:[u8;3]) {
    let (w,z,data):(_,_,&[u8])=if cell%13==0 {
        (12,cell/13,include_bytes!("../../kernel/src/hardware/framebuffer/spleen-12x24.bin"))
    } else if cell%10==0 {
        (9,cell/10,include_bytes!("../../kernel/src/hardware/framebuffer/spleen-9x18.bin"))
    } else if cell%11==0 {
        (10,cell/11,include_bytes!("../../kernel/src/hardware/framebuffer/spleen-10x20.bin"))
    } else {(8,cell/9,include_bytes!("../../kernel/src/hardware/framebuffer/spleen-8x16.bin"))};
    let index=if ch=='é' {95+73} else {ch as usize-32};
    let pas=(w+7)/8;
    for dy in 0..h {for dx in 0..cell {
        let actif=dx/z<w && dy/z<2*w && data[(index*2*w+dy/z)*pas+dx/z/8]&(128>>(dx/z%8))!=0;
        let c=if actif {[255,255,255]} else {[5,12,22]};
        assert_eq!(p[(y+dy)*stride+dx],couleur(shifts,c));
    }}
}

#[test]
fn matrice() {
    const GARDE:u32=0x6daecd09;
    for (w,h) in [(640,480),(800,600),(1024,768),(1280,720),(1366,768),
                  (1920,1080),(2560,1440),(3840,2160),(643,485)] {
        for shifts in [[0,8,16],[16,8,0]] {
            let stride=w+7;
            let mut p=vec![GARDE; stride*h+2];
            let t=std::time::Instant::now();
            let screen=Screen::tampon_test(&mut p[1..=stride*h],w,h,stride,shifts);
            let mut r=Rapport::new(screen).unwrap();
            let (_,_,cols,total)=r.surface();
            let (cell,pas)=match (w,h) {
                (1920,1080)=>(9,18),(2560,1440)=>(13,26),(3840,2160)=>(20,40),_=>(9,18)
            };
            assert_eq!((cols,total),(w/cell,h/pas));
            let rows=total-1;
            let texte="é".repeat(cols+1);
            r.line(&texte);
            verifier(&p[1+(cols-1)*cell..],stride,0,'é',cell,pas,shifts);
            for y in [0,pas] {verifier(&p[1..],stride,y,'é',cell,pas,shifts);}
            for _ in 2..rows {r.line("A");}
            r.line("B");
            r.terminer(true);
            verifier(&p[1..],stride,0,'B',cell,pas,shifts);
            verifier(&p[1..],stride,rows*pas,'O',cell,pas,shifts);
            r.page(false);
            verifier(&p[1..],stride,0,'é',cell,pas,shifts);
            r.defiler(2);
            verifier(&p[1..],stride,0,'A',cell,pas,shifts);
            r.page(true);
            r.line(&"X".repeat(BUDGET));
            assert!(!r.place("suite"));
            verifier(&p[1..],stride,rows*pas,'R',cell,pas,shifts);
            assert!(p[1..=stride*h].chunks_exact(stride).all(|row|row[w..].iter().all(|v|*v==GARDE)));
            assert_eq!(p[0],GARDE); assert_eq!(p[stride*h+1],GARDE);
            println!("{w}x{h} {shifts:?} cols={cols} rows={} scratch={}us",total,t.elapsed().as_micros());
        }
    }
}

#[cfg(feature = "nsh-hid-6e")]
mod hardware {
    pub(crate) use crate::framebuffer;
}
#[cfg(feature = "nsh-hid-6e")]
#[allow(unexpected_cfgs)]
#[path = "../../kernel/src/console.rs"]
mod console;

#[cfg(feature = "nsh-hid-6e")]
#[test]
fn saisie_et_curseur() {
    let shifts = [16, 8, 0];
    for (w, h, dx) in [(1024, 768, 9), (1920, 1080, 9), (1920, 1200, 11), (3840, 2160, 20)] {
        let mut pixels = vec![0; w*h];
        let screen = Screen::tampon_test(&mut pixels, w, h, w, shifts);
        let mut saisie = console::InputEcho::new(screen).unwrap();
        saisie.enable_caret();
        saisie.write("\nqé");
        let y = 3*dx;
        verifier(&pixels[dx..], w, y, 'q', dx, 2*dx, shifts);
        verifier(&pixels[2*dx..], w, y, 'é', dx, 2*dx, shifts);
        saisie.move_column(false);
        for ligne in y+2*dx-2..y+2*dx {
            let debut = ligne*w+2*dx;
            assert!(pixels[debut..debut+dx-1].iter().all(|&v| v==0xffffff));
            assert!(pixels[debut+dx-1..debut+2*dx].iter().all(|&v| v==0x050c16));
        }
        saisie.clear();
        assert!(pixels[dx*w..].iter().all(|&v| v==0x050c16));
    }
}

// Toute la table doit conserver les pixels, y compris accents, jambages
// et cases vides. La bande de curseur reste extérieure aux caractères.
#[test]
fn repertoire_complet() {
    let alphabet=(32..127).chain(160..256).chain([338,339,376,8364]);
    for (w,h,g,z,bits) in [
        (1280,720,8,1,&include_bytes!("../../kernel/src/hardware/framebuffer/spleen-8x16.bin")[..]),
        (1920,1080,8,1,&include_bytes!("../../kernel/src/hardware/framebuffer/spleen-8x16.bin")[..]),
        (1920,1200,10,1,&include_bytes!("../../kernel/src/hardware/framebuffer/spleen-10x20.bin")[..]),
        (2560,1440,12,1,&include_bytes!("../../kernel/src/hardware/framebuffer/spleen-12x24.bin")[..]),
        (3840,2160,9,2,&include_bytes!("../../kernel/src/hardware/framebuffer/spleen-9x18.bin")[..])
    ] {
        let police=Trame::automatique(w,h);
        let (dx,dy)=((g+1)*z,(2*g+2)*z);
        assert_eq!((police.colonne(),police.ligne()),(dx,dy));
        let pas:usize=(g+7)/8;
        assert_eq!(bits.len(),195*2*g*pas);
        if (w,h)==(1920,1080) {
            assert_eq!((w/dx,h/dy,w%dx,h%dy),(213,60,3,0));
        }
        if g==9 {
            assert_eq!((w/dx,h/dy),(192,54));
            let mut vus=std::collections::BTreeSet::new();
            for (i,glyphe) in bits.chunks_exact(36).enumerate() {
                assert!(glyphe.chunks_exact(2).all(|x| x[1]&127==0));
                assert_eq!(glyphe.iter().all(|&x|x==0),matches!(i,0|95));
                assert_eq!(vus.insert(glyphe),i!=95,"doublon {i}");
            }
        }
        for (i,c) in alphabet.clone().enumerate() {
            let mut mem=vec![0;dx*dy];
            let mut e=Screen::tampon_test(&mut mem,dx,dy,dx,[16,8,0]);
            police.tracer(&mut e,0,0,char::from_u32(c).unwrap(),1);
            for (j,&v) in mem.iter().enumerate() {
                let (x,y)=((j%dx)/z,(j/dx)/z);
                let allume=x<g && y<2*g && bits[(i*2*g+y)*pas+x/8]&(128>>(x%8))!=0;
                assert_eq!(v,u32::from(allume),"U+{c:04X} {x},{y}");
            }
        }
        println!("Spleen {w}x{h} grille {}x{} | 195 glyphes conformes",w/dx,h/dy);
    }
}
