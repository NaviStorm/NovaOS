//! L'état du pilote reste vivant pendant l'exécution de QEMU. Le pair fournit ses propres octets.
mod support;
use ethernet_pci::{port::Etat, registres, selection::Profil, silicium::Rx};
use std::{env, fs, path::Path, process::Command};
use support::*;

fn main() {
    let a: Vec<_> = env::args_os().collect();
    let dir = Path::new(&a[1]);
    let mut port = port_neuf(Profil::I82574L);
    let mut registre = String::new();
    for i in 0..10 {
        let w = port.configuration_anneaux(bail(), i).unwrap().unwrap();
        registre.push_str(&format!("{:x} {:x}\n", w.offset, w.valeur));
    }
    assert!(port.configuration_anneaux(bail(), 10).unwrap().is_none());
    fs::write(dir.join("bases.txt"), registre).unwrap();
    // Lire les registres et l'état du PHY du modèle QEMU avant la soumission.
    let mut hw = Command::new("python3")
        .arg("-B")
        .arg(&a[2])
        .arg("--materiel")
        .args(&a[3..])
        .arg(dir)
        .spawn()
        .unwrap();
    let point = |nom: &str| {
        let end = std::time::Instant::now() + std::time::Duration::from_secs(30);
        while !dir.join(nom).is_file() {
            if dir.join("echec").exists() || std::time::Instant::now() >= end {
                panic!("Témoin absent {nom}");
            }
            std::thread::sleep(std::time::Duration::from_millis(5));
        }
    };
    point("annonce.txt");
    let annonce: Vec<u16> = fs::read_to_string(dir.join("annonce.txt"))
        .unwrap()
        .split_whitespace()
        .map(|w| u16::from_str_radix(w, 16).unwrap())
        .collect();
    let bmcr = registres::relancer_negociation(annonce[0], annonce[1], annonce[2]).unwrap();
    fs::write(dir.join("relancer.tmp"), format!("{bmcr:x}")).unwrap();
    fs::rename(dir.join("relancer.tmp"), dir.join("relancer.txt")).unwrap();
    point("registres.txt");
    let r: Vec<u32> = fs::read_to_string(dir.join("registres.txt"))
        .unwrap()
        .split_whitespace()
        .map(|w| u32::from_str_radix(w, 16).unwrap())
        .collect();
    assert_eq!(
        ethernet_pci::silicium::station(Profil::I82574L, r[0], r[1]).unwrap(),
        LOCAL
    );
    assert!(matches!(
        port.lien(bail(), [r[2] as u16, r[3] as u16], r[4]).unwrap(),
        ethernet_pci::silicium::Lien::Actif { .. }
    ));
    let tx = trame(true, 114, 42);
    let mut copie = vec![0; tx.len()];
    let dt = port.emettre(bail(), 0, &tx, &mut copie).unwrap();
    fs::write(dir.join("tx.bin"), copie).unwrap();
    fs::write(dir.join("tx-desc.bin"), dt.octets).unwrap();
    let mut rd = Vec::new();
    for _ in 0..4 {
        rd.extend_from_slice(&port.preter_rx(bail()).unwrap().octets);
    }
    fs::write(dir.join("rx-desc.bin"), rd).unwrap();
    let rx_tail = registres::producteur(Profil::I82574L, false, 3);
    let tx_tail = registres::producteur(Profil::I82574L, true, 0);
    fs::write(
        dir.join("publier.tmp"),
        format!(
            "{:x} {:x}\n{:x} {:x}\n",
            rx_tail.offset, rx_tail.valeur, tx_tail.offset, tx_tail.valeur
        ),
    )
    .unwrap();
    fs::rename(dir.join("publier.tmp"), dir.join("publier.txt")).unwrap();
    assert!(hw.wait().unwrap().success());
    let observe = |f: &str| fs::read(dir.join(f)).unwrap();
    assert_eq!(observe("pair-recu.bin"), tx);
    assert_eq!(
        port.dd_intel(
            bail(),
            0,
            dt.serie,
            &observe("tx-retour.bin").try_into().unwrap()
        ),
        Ok(1)
    );
    let frame = observe("rx.bin");
    let desc = observe("rx-retour.bin").try_into().unwrap();
    assert_eq!(frame, observe("pair-emis.bin"));
    assert_eq!(
        port.recevoir(bail(), 0, 1, &desc, &frame),
        Ok(Rx::Trame(frame.len()))
    );
    let cause = u32::from_le_bytes(observe("irq.bin").try_into().unwrap());
    let irq = port.irq(bail(), cause).unwrap();
    assert!(irq.tx && irq.rx);
    // Trois RX restent postés. Le modèle ne simule aucun reçu matériel de restitution.
    assert_eq!(port.retirer(bail()), Ok(Etat::Quarantaine));
    println!(
        "82574L QEMU : TX {} RX {} IRQ {cause:08x}, trois RX retenus",
        tx.len(),
        frame.len()
    );
}
