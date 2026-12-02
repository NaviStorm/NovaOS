// SPDX-License-Identifier: MIT
#![cfg(test)]
#![allow(dead_code)]
extern crate alloc;
#[path="../../kernel/src/hardware/framebuffer.rs"]
mod framebuffer;
use framebuffer::Screen;
use font8x8::legacy::{BASIC_LEGACY, LATIN_LEGACY};
#[path="../../kernel/src/console/glyphes.rs"]
mod glyphes;
use glyphes::glyph;
#[path="../../kernel/src/console/rapport.rs"]
mod rapport;
use rapport::{Police,Rapport,BUDGET};

fn couleur(shifts:[u8;3], c:[u8;3])->u32 {
    (0..3).map(|i|u32::from(c[i])<<shifts[i]).sum()
}
fn verifier(p:&[u32],stride:usize,x:usize,y:usize,g:[u8;8],h:usize,shifts:[u8;3]) {
    for dy in 0..h {for dx in 0..8 {
        let c=if g[dy*8/h]&(1<<dx)==0 {[16,24,39]} else {[232,241,251]};
        assert_eq!(p[(y+dy)*stride+x+dx],couleur(shifts,c));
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
            let (cols,rows)=(w/8,h/8-1);
            let texte="é".repeat(cols+1);
            r.line(&texte);
            for y in [0,8] {verifier(&p[1..],stride,0,y,LATIN_LEGACY[73],8,shifts);}
            for _ in 2..rows {r.line("A");}
            r.line("B");
            r.terminer(true);
            verifier(&p[1..],stride,0,0,BASIC_LEGACY[66],8,shifts);
            verifier(&p[1..],stride,0,rows*8,BASIC_LEGACY[79],8,shifts);
            r.page(false);
            verifier(&p[1..],stride,0,0,LATIN_LEGACY[73],8,shifts);
            r.defiler(2);
            verifier(&p[1..],stride,0,0,BASIC_LEGACY[65],8,shifts);
            r.page(true);
            assert!(r.police(Police::Haute));
            r.page(false);r.page(false);
            verifier(&p[1..],stride,0,0,LATIN_LEGACY[73],16,shifts);
            assert!(r.police(Police::Compacte));
            r.line(&"X".repeat(BUDGET));
            assert!(!r.place("suite"));
            verifier(&p[1..],stride,0,rows*8,BASIC_LEGACY[82],8,shifts);
            assert!(p[1..=stride*h].chunks_exact(stride).all(|row|row[w..].iter().all(|v|*v==GARDE)));
            assert_eq!(p[0],GARDE); assert_eq!(p[stride*h+1],GARDE);
            println!("{w}x{h} {shifts:?} cols={cols} rows={} scratch={}us",h/8,t.elapsed().as_micros());
        }
    }
}
