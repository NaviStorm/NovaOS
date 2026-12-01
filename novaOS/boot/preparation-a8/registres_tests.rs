// SPDX-License-Identifier: MIT
#[path = "../../kernel/src/hardware/physical_dma/lecture.rs"]
mod lecture;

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
        let mesures = unsafe { lire(page.as_ptr() as usize) }.unwrap();
        assert!(!mesures.racine);
        assert_eq!(mesures.file, Some(true));
        assert_eq!(mesures.interruptions, Some(false));
        page[0xb8 / 8] = u64::MAX;
        assert!(unsafe { lire(page.as_ptr() as usize) }.is_none());
    }

    #[test]
    fn exige_un_descripteur_mmio_uc_individuel() {
        let mut desc = [0u8; 40];
        desc[0] = 11;
        desc[8..16].copy_from_slice(&0xfed90000u64.to_le_bytes());
        desc[24] = 1;
        desc[32] = 1;
        assert!(page_mmio_efi(&desc, 40, 0xfed90000));
        desc[24] = 2;
        assert!(!page_mmio_efi(&desc, 40, 0xfed90000));
    }
}
