// SPDX-License-Identifier: MIT
#[path = "../../kernel/src/hardware/physical_dma/lecture.rs"]
mod lecture;
#[path = "../../kernel/src/hardware/physical_dma/fermeture.rs"]
mod fermeture;

#[cfg(test)]
mod tests {
    use super::lecture::*;

    #[test]
    fn presence_des_structures_sans_dereferencement() {
        let mut page = [0u64; 512];
        page[0] = 0x10;
        let base = page.as_ptr() as usize;
        assert_eq!(unsafe { lire(base) }.unwrap().file, None);
        page[2] = 0x0a;
        page[0x20 / 8] = 0x400;
        page[0x90 / 8] = 0x1000;
        page[0xb8 / 8] = 7;
        page[0x30 / 8] = 0x41 << 32;
        let mesures = unsafe { lire(page.as_ptr() as usize) }.unwrap();
        assert_eq!(mesures.fsts, 0x41);
        assert!(!mesures.racine);
        assert_eq!(mesures.file, Some(true));
        assert_eq!(mesures.interruptions, Some(false));
        page[0xb8 / 8] = u64::MAX;
        assert!(unsafe { lire(page.as_ptr() as usize) }.is_err());
    }

    #[test]
    fn exige_un_descripteur_mmio_uc_individuel() {
        let mut desc = [0u8; 40];
        desc[0] = 11;
        desc[8..16].copy_from_slice(&0xfed90000u64.to_le_bytes());
        desc[24] = 1;
        desc[32] = 1;
        let p = 0xfed90000;
        assert_eq!(page_mmio_efi(&desc, 40, p, &[p]), Ok(()));
        desc[39] = 0x80;
        assert_eq!(page_mmio_efi(&desc, 40, p, &[p]), Err("ressource runtime EFI"));
        desc[39] = 0;
        desc[24] = 2;
        assert_eq!(page_mmio_efi(&desc, 40, p, &[p]), Err("aperture EFI non attribuee"));
        assert_eq!(page_mmio_efi(&desc, 40, p, &[p, p]), Err("aperture EFI non attribuee"));
        assert_eq!(page_mmio_efi(&desc, 40, p + 4096, &[p + 4096, p]), Ok(()));
        assert_eq!(page_mmio_efi(&[desc, desc].concat(), 40, p, &[p]), Err("chevauchement EFI"));
        desc[0]=0;
        assert_eq!(page_mmio_efi(&desc, 40, p, &[p]), Err("EFI type autre que MMIO"));
        desc[0]=11; desc[32]=9;
        assert_eq!(page_mmio_efi(&desc, 40, p, &[p]), Err("cache EFI autre que UC seul"));
        assert_eq!(page_mmio_efi(&desc, 40, p-4096, &[p]), Err("absent de la carte EFI"));
    }
}

#[test]
fn observation_limitee_aux_offsets_documentes() {
    use std::cell::RefCell;
    for (ecap,qi,ir) in [(0,false,false),(2,true,false),(8,false,true),(10,true,true)] {
        let acces = RefCell::new(Vec::new());
        let r = lecture::observer(|off| match off {
            0 => 0x10,
            0x1c | 0x34 => 0,
            _ => panic!("offset 32 bits interdit"),
        }, |off| {
            acces.borrow_mut().push(off);
            match off {
                8 => 47<<16, 16 => ecap, 0x20 => 0x12345400,
                0x90 if qi => 0x22345000, 0xb8 if ir => 0x32345000,
                _ => panic!("aucune lecture indirecte admise"),
            }
        }).unwrap();
        assert!(r.racine);
        assert_eq!(r.mode_racine,1);
        assert_eq!(r.file,qi.then_some(true));
        assert_eq!(r.interruptions,ir.then_some(true));
        for (off,present) in [(8,true),(16,true),(0x20,true),(0x90,qi),(0xb8,ir)] {
            assert_eq!(acces.borrow().iter().filter(|&&o|o==off).count(), if present {2} else {0});
        }
    }
}

#[test]
fn faute_ou_racine_changeante_refusee() {
    use std::cell::Cell;
    for off in [0x34, 0x20, 0x90, 0xb8] {
        let n = Cell::new(0);
        let change = || { n.set(n.get()+1); n.get() };
        assert!(lecture::observer(
            |o| if o==0 {0x10} else if o==off {change()} else {0},
            |o| if o==16 {10} else if o==off {u64::from(change())} else {0}
        ).is_err());
    }
}
