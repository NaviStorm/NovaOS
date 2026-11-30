// SPDX-License-Identifier: MIT
//! Relais CPU de la qualification Q35, réservé à la VM jetable. Le superviseur
//! QTest possède le périphérique émulé. Aucune adresse de bus n'est déléguée.
#![no_std]
#![no_main]
#![allow(dead_code)]
#[path = "../../user/ethernet/canal.rs"]
mod canal;
#[path = "../../user/storage/runtime.rs"]
mod runtime;
use canal::{Canal, FRAME, require};
use core::sync::atomic::{AtomicU64, Ordering};
use runtime::*;
const NIC: u64 = 0x4554485043490002;
const BOITE: usize = 0x401100;
fn mot(n: usize) -> &'static AtomicU64 {
    // Mots alignés dans la page DATA privée de ce processus test.
    unsafe { &*((BOITE + n * 8) as *const AtomicU64) }
}
fn deposer(offset: usize, data: &[u8]) {
    for (i, &v) in data.iter().enumerate() {
        unsafe { core::ptr::write_volatile((BOITE + offset + i) as *mut u8, v) };
    }
}
fn charger(offset: usize, data: &mut [u8]) {
    for (i, v) in data.iter_mut().enumerate() {
        *v = unsafe { core::ptr::read_volatile((BOITE + offset + i) as *const u8) };
    }
}
fn servir(c: Canal) -> Result<()> {
    for serie in 1..=u64::MAX {
        let m = c.recevoir(NIC)?;
        let msg = &m.payload[..m.len as usize];
        require(!msg.is_empty())?;
        let mut frame = [0; FRAME];
        let tx = if msg[0] == 3 {
            require(msg.len() == 36)?;
            let n = usize::from(u16::from_le_bytes([msg[34], msg[35]]));
            require((60..=FRAME).contains(&n))?;
            c.prendre(1, &mut frame[..n])?;
            deposer(256, &frame[..n]);
            n
        } else {
            0
        };
        deposer(64, msg);
        mot(2).store(msg.len() as u64, Ordering::Relaxed);
        mot(3).store(tx as u64, Ordering::Relaxed);
        mot(0).store(serie, Ordering::Release);
        let debut = value(call(CLOCK_UTC, 0, 0, 0))?;
        while mot(1).load(Ordering::Acquire) != serie {
            require(value(call(CLOCK_UTC, 0, 0, 0))?.saturating_sub(debut) < 12)?;
            call(THREAD_YIELD, 0, 0, 0);
        }
        let n = mot(4).load(Ordering::Relaxed) as usize;
        let donnees = mot(5).load(Ordering::Relaxed) as usize;
        require((1..=128).contains(&n) && donnees <= FRAME && (donnees == 0 || msg[0] == 5))?;
        let mut reponse = [0; 128];
        charger(64, &mut reponse[..n]);
        if donnees > 0 {
            charger(256, &mut frame[..donnees]);
        }
        c.envoyer(NIC, &reponse[..n])?;
        if donnees > 0 {
            c.offrir(1, &frame[..donnees])?;
        }
        if msg[0] == 9 {
            return Ok(());
        }
    }
    Err(REFUSED)
}
#[unsafe(no_mangle)]
extern "C" fn run() -> ! {
    let r = Canal::new(config(2), config(1), config(1)).and_then(servir);
    exit(r.err().unwrap_or(OK))
}
