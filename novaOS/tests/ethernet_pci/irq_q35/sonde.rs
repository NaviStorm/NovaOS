// SPDX-License-Identifier: MIT
#![no_std]
#[path = "../../../kernel/src/hardware/physical_dma/iec.rs"]
mod iec;
#[allow(dead_code)]
#[path = "../../../kernel/src/hardware/physical_dma/lecture.rs"]
mod lecture;

#[unsafe(no_mangle)]
pub unsafe extern "C" fn relever(page: usize) {
    // Le banc a identifié le périphérique dans le FlatView avant de lancer son BSP.
    if let Some(r) = unsafe { lecture::lire(page) } {
        let out = 0x6000 as *mut u64;
        for (i, mot) in [u64::from(r.version), r.cap, r.ecap, u64::from(r.gsts)]
            .into_iter()
            .enumerate()
        {
            unsafe { out.add(i).write_volatile(mot) };
        }
    }
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn retirer() {
    // Uniquement dans la ROM de laboratoire. Le banc a masqué la source
    // et publié l'IRTE absente avant de déposer la demande dans 0x6050.
    let sequence = unsafe { (0x6050 as *const u32).read_volatile() };
    let file = iec::File {
        registres: unsafe { (0x5000 as *const usize).read_volatile() },
        irta: 0x200003 | (u64::from(unsafe { (0x5008 as *const u32).read_volatile() }) << 11),
        queue_va: 0x201000,
        queue_pa: 0x201000,
        wait_va: 0x202000,
        wait_pa: 0x202000,
    };
    let budget = core::cell::Cell::new(1_000_000u32);
    let termine = unsafe {
        iec::invalider(&file, 5, sequence, || {
            let n = budget.get();
            budget.set(n.saturating_sub(1));
            n == 0
        })
    };
    unsafe { (0x6054 as *mut u32).write_volatile(if termine { sequence } else { u32::MAX }) };
}
