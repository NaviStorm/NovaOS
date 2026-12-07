// SPDX-License-Identifier: MIT
// Injection réservée à l'extraction privée du noyau de qualification.
pub(crate) fn run_example() {
    let emulation = option_env!("NOVA_82574_INTEGRE").is_some();
    if emulation {
        heap::with_pages(|m| {
            crate::memory::user::epingler_pci(m);
            Ok(())
        })
        .unwrap();
    }
    let trames = if emulation { 36 } else { 288 };
    let libres = heap::audit(true);
    let slots = with(|s| s.audit());
    // Les injections portent sur la seule copie du courtier synthétique. Le même
    // ELF de pilote est lancé pour les scénarios positifs et négatifs.
    let cas: &[(u64, bool, u64)] = if emulation {
        &[(3, true, 0)]
    } else {
        &[
            (1, true, 0),
            (1, false, 0),
            (2, true, 0),
            (2, false, 0),
            (3, true, 0),
            (3, false, 0),
            (1, true, 1),
            (2, true, 2),
            (3, true, 3),
            (1, true, 4),
            (2, true, 5),
            (2, true, 6),
            (3, true, 7),
            (1, true, 8),
        ]
    };
    for &(profil, boite, faute) in cas {
        let ([client, service, pilote, modele], racines) = {
            let _guard = Guard::new();
            let elf: &[u8] = if profil == 1 {
                include_bytes!(env!("NOVA_ALX_PCI"))
            } else {
                include_bytes!(env!("NOVA_INTEL_PCI"))
            };
            let d = create_image(elf, &[], None, None).unwrap();
            let h =
                create_image(include_bytes!(env!("NOVA_COURTIER_PCI")), &[], None, None).unwrap();
            let s = create_image(
                include_bytes!(concat!(env!("OUT_DIR"), "/ethernet_port.bin")),
                &[],
                None,
                None,
            )
            .unwrap();
            let c = create_image(
                include_bytes!(concat!(env!("OUT_DIR"), "/ethernet_client.bin")),
                &[],
                None,
                None,
            )
            .unwrap();
            let racines = with(|k| {
                let (front, client) =
                    liaison_ethernet::installer(k, s.0, c.0, boite, true).unwrap();
                let (back, driver) =
                    liaison_ethernet::installer(k, s.0, d.0, boite, false).unwrap();
                let (hw, droit) = liaison_ethernet::installer(k, h.0, d.0, boite, true).unwrap();
                let boot = crate::boot_id::current().unwrap();
                let inc = k
                    .processes
                    .get(c.0)
                    .instance
                    .identity(Some(boot))
                    .unwrap()
                    .instance;
                let epoch = k.processes.get(s.0).instance.serial;
                let ident = [
                    (5, c.0.number),
                    (7, u64::from_le_bytes(boot[..8].try_into().unwrap())),
                    (8, u64::from_le_bytes(boot[8..].try_into().unwrap())),
                    (9, front[0]),
                    (18, inc),
                ];
                let set = |p: Pid, words: &[(usize, u64)]| {
                    heap::with_pages(|m| {
                        let e = k.processes.get(p).space.as_ref().unwrap();
                        for &(i, v) in words {
                            e.write_data(m, i, v);
                        }
                        Ok(())
                    })
                    .unwrap();
                };
                set(
                    c.0,
                    &[
                        (1, client[0]),
                        (2, client[1]),
                        (6, epoch),
                        (11, 0),
                        (12, trames),
                    ],
                );
                set(s.0, &ident);
                set(
                    s.0,
                    &[
                        (1, front[0]),
                        (2, front[1]),
                        (3, back[0]),
                        (4, back[1]),
                        (6, epoch),
                        (16, 0),
                        (17, 7),
                    ],
                );
                set(d.0, &ident);
                set(
                    d.0,
                    &[
                        (0, 0x4554485043490001),
                        (1, 1),
                        (2, epoch),
                        (12, droit[0]),
                        (13, droit[1]),
                        (14, driver[0]),
                        (15, driver[1]),
                    ],
                );
                set(h.0, &[(0, profil), (1, hw[0]), (2, hw[1]), (3, faute)]);
                // Identité de comparaison dans le modèle CPU. Aucune nouvelle racine IPC.
                if !emulation && matches!(profil,1|2) {
                    set(h.0,&ident);
                    set(h.0,&[(6,epoch)]);
                }
                if emulation {
                    let page = heap::with_pages(|m| {
                        Ok(k.processes
                            .get(h.0)
                            .space
                            .as_ref()
                            .unwrap()
                            .page_temoin_pci(m))
                    })
                    .unwrap();
                    hal::log(format_args!("BANC PCI relais {page:x}"));
                }
                let racines = [c.0, s.0, d.0, h.0].map(|p| k.ipc.racines_pilotes(p));
                assert_eq!(racines, [0, 4, 0, 2]);
                hal::log(format_args!(
                    "Ethernet PCI montage profil={profil} boite={boite} racines={racines:?} pages_IPC={}",
                    k.ipc.pages()
                ));
                [
                    (s.0, front, c.0, client),
                    (s.0, back, d.0, driver),
                    (h.0, hw, d.0, droit),
                ]
            });
            ([c, s, d, h], racines)
        };
        let issue_pilote = pilote.join();
        if faute != 0 {
            let _guard = Guard::new();
            with(|s| {
                for (pid, keys, titulaire, derives) in racines {
                    liaison_ethernet::retirer(s, pid, keys);
                    assert!(
                        derives
                            .into_iter()
                            .all(|key| s.ipc.lookup(titulaire, key, 0).is_err())
                    );
                    assert!(
                        keys.into_iter()
                            .all(|key| s.ipc.lookup(pid, key, 0).is_err())
                    );
                }
            });
        }
        let issues = [modele.join(), issue_pilote, service.join(), client.join()];
        hal::log(format_args!(
            "Ethernet PCI issues modele/pilote/port/client={issues:?}"
        ));
        if faute == 0 {
            assert!(issues.iter().all(|i| *i == Outcome::Exit(0)));
        } else {
            assert_eq!(issues[0], Outcome::Exit(0));
            match faute {
                1 | 3 => assert_eq!(issues[1], Outcome::Exit(DENIED)),
                7 => assert!(matches!(
                    issues[1],
                    Outcome::Exit(DENIED | CLOSED | REVOKED)
                )),
                8 => assert_eq!(issues[1], Outcome::Exit(TIMED_OUT)),
                _ => assert_eq!(issues[1], Outcome::Exit(REFUSED)),
            }
            assert!(
                issues[2..]
                    .iter()
                    .all(|i| matches!(i, Outcome::Exit(code) if *code != 0))
            );
        }
        assert!(with(|s| s.processes.slots.iter().all(Option::is_none)
            && s.audit() == slots
            && s.ipc.pages_bulk_count() == 0));
        assert_eq!(heap::audit(true), libres);
        if faute != 0 {
            hal::log(format_args!(
                "Ethernet PCI refus profil={profil} faute={faute} racines_fermees=6 derives_inutilisables=6 restitution_CPU=OK"
            ));
            continue;
        }
        hal::log(format_args!(
            "Ethernet PCI valide profil={profil} boite={boite} trames={trames} restitution_CPU=OK"
        ));
    }
    hal::log(format_args!("Ethernet PCI qualification Ring3 terminee"));
}
