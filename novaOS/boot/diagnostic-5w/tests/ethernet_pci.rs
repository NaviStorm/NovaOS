// SPDX-License-Identifier: MIT
#![cfg(feature = "ethernet-pci")]
#![allow(dead_code)]
extern crate alloc;

#[path = "../../diagnostic-5e/catalogue.rs"]
mod catalogue;
#[path = "../ethernet.rs"]
mod ethernet;
#[path = "../../diagnostic-5e/topologie5i.rs"]
mod topologie5i;

fn fonction(vendor: u16, device: u16) -> topologie5i::Function {
    topologie5i::Function {
        id: topologie5i::Rid {
            seg: 0,
            bus: 0,
            dev: 1,
            fun: 0,
        },
        ident: u32::from(device) << 16 | u32::from(vendor),
        command: 0,
        class: 0x020000,
        header: 0,
        bridge: None,
    }
}

#[test]
fn catalogue_signe_et_perimetre_reel_de_l_image() {
    let policy = catalogue::policy(3).unwrap();
    let cat = ethernet::catalogue(&policy).unwrap();
    let mut comptes = [0usize; 3];
    for ligne in include_str!("../../../user/ethernet-pci/perimetre.csv")
        .lines()
        .skip(1)
    {
        let c: Vec<_> = ligne.split(',').collect();
        let numero = |s: &str| u16::from_str_radix(s, 16).unwrap();
        let f = fonction(numero(c[0]), numero(c[1]));
        comptes[0] += 1;
        assert!(
            ethernet::diagnostic(&cat, &f, 0xff)
                .unwrap()
                .ends_with("variante non qualifiee")
        );
        if let Some((r, profil)) = c[6].split_once(':') {
            let verdict = ethernet::diagnostic(&cat, &f, numero(r) as u8).unwrap();
            let prefixe = match profil {
                "AlxB0" => "alx B0 ELF verifie",
                "I219Tgp" => "e1000e TGP ELF verifie",
                "I82574L" => "e1000e 82574L ELF verifie",
                _ => panic!("profil absent du témoin"),
            };
            assert!(verdict.starts_with(prefixe));
            comptes[1] += 1;
        } else {
            assert!(
                ethernet::diagnostic(&cat, &f, 0)
                    .unwrap()
                    .ends_with("variante non qualifiee")
            );
            comptes[2] += 1;
        }
    }
    assert_eq!(comptes, [120, 10, 110]);
    assert_eq!(
        ethernet::diagnostic(&cat, &fonction(0x1234, 0x1111), 0).unwrap(),
        "profil inconnu"
    );
    let mut wifi = fonction(0x8086, 0x15fc);
    wifi.class = 0x028000;
    assert_eq!(
        ethernet::diagnostic(&cat, &wifi, 0x20).unwrap(),
        "profil inconnu"
    );
}
