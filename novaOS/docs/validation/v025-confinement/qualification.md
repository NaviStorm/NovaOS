# Qualification du lot · Qualification results

[FR](README.md) · [EN](README.en.md) · [Recette / Replay](reproduire.md) · [Construction](construction.json) · [SHA-256](SHA256SUMS)

## Portée et exécution · Scope and execution

Base physique acceptée `ffb8272289813a784238fc5f5bbea067f9d1795f`. Sources des binaires `11c871f067950d80f0c6bb1204ba0f6426d0c4d3`. Comparateur corrigé `dc80aeb8fe2d4ca301dbe8f27c06d9f2f9e72b63`. Vérificateur historique et dossier à la révision du présent rapport. Même noyau passif avant et après correction du comparateur. Aucune modification de version officielle.

Accepted physical base, binary source revision and corrected comparator are identified above. Use this report's revision for offline historical checks. Passive kernel unchanged across the comparator fix. Official release unchanged.

| Vérification / Check | Résultat observé / Observed result |
|---|---|
| Image | Deux constructions séparées, arbres de démarrage identiques, comparaison intégrale et SHA de la copie d'archive / Two builds, equal boot trees, full byte comparison and matching archived digest |
| [Q35 passif](qualification.json) | 10/10 candidat, trois entrées, 1/2/4/6/8 CPU, xAPIC et x2APIC, 0/2/4/6 et 0/1/2/4/5/6, cartes fragmentées et hautes. Ancien témoin R02 Occupied séparé / All candidate boots and entries passed. Sparse IDs, fragmented and high maps. Separate historical Occupied control |
| [HHDM](comparaison.json) | Ancienne copie de 180/181 entrées, Missing à 4 Gio. Deux variantes corrigées 181/181 / Old copy misses 4 GiB. Both corrected variants copy all entries |
| R05 | Contre-exemple historique 22/32 relu sur archive. Aucun R05 candidat. [Prologue](pile.txt) des deux ELF 76 264 octets hors registres sauvés. Témoin optique 196 608 intact, y compris sept refus USB / Archived failure replay, no recurrence. Both prologues checked excluding saved registers, optical sentinel intact including seven USB denials |
| PCI, VT-d | 9/9 fonctions, 738 retraits RO/NX/UC vérifiés par démarrage candidat, zéro incertain, zéro pilote. Refus attendu faute de décodeur indépendant Q35 / All functions, verified removals, no uncertainty or driver. Missing Q35 decoder denied |
| Supports / Media | Empreintes USB et témoins SATA/NVMe, contrôles de compteurs et traces dans la fenêtre du banc. Six altérations GPT/FAT refusées sur chaque profil / Digests, counters and traces within the bench observation window. Six GPT/FAT corruptions rejected per profile |
| [ArmVirt](qualification.json) | Concordance GICv2 avant démarrage, rendez-vous SMP et protection du code sur 1/2/4/8 CPU / GICv2 preflight, SMP rendezvous and code protection across four boots |
| [Hôtes](tests-hotes.txt) | Darwin ARM64 et x86_64 Rosetta. EFI, 31 tests du parcours natif, 16 MMIO, 24 remise, 6 registres par ISA, contrôles optiques et 48 sélecteurs inchangés / Both hosts, per-ISA counts, optical checks, unchanged 48 selectors |
| [Rejeu des PC](groupes.txt) | Même résultat du calculateur Rust sur les quatre projections avec les deux ISA. Aucun droit / Both host ISAs agree across four projections. No grant |

Les essais couvrent aussi les chaînes PCIe, DPC, VC/MFVC, VSEC, BAR, exclusions EFI/PI, instabilité, alias, contrôle ACS décalé, séparation synthétique avec réintégration par alias, version mixte, retrait et mutation du décodeur. Les deux anciens manifestes ([collecte](../v025-collecte-groupee/qualification.md) et [PI](../v025-attribution-pi/qualification.md)) restent relus avec leurs attentes historiques. Sur la projection ancienne à 678 mots, deux contrôles ACS sont désormais explicitement manquants. 34 fonctions passent localement, le veto GM107 demeure. Le test autonome sans NOVA_ANNEXE ignore un cas, exécuté dans les deux suites qui fournissent la donnée (8/8 chacune).

Other cases include PCIe chains, DPC, VC/MFVC, VSEC, BARs, EFI/PI exclusions, instability, aliases, shifted ACS, synthetic separation rejoined by alias, mixed versions, removal and decoder change. Historical expectations remain pinned for the previous two archives. Of the old 678-word projection, two functions now explicitly lack ACS control, 34 pass locally and GM107 remains denied. The standalone optical test skips one case without NOVA_ANNEXE. Both producer runs include it (8/8 each).

## Incident du comparateur · Comparator incident

Un premier démarrage STANDARD a atteint le verdict. Le traitement hôte de [cette capture](incident.png) et de [son journal](incident.txt) a échoué. Dans 11c871f0 l'import local de re dans la branche QR masquait le module avant même cette branche. Reproduction hors ligne sur la capture conservée, UnboundLocalError, puis 65 103 faux écarts après retrait du seul import. La vue attendue commençait encore au titre, deux lignes après les temps. Après correction des deux causes, zéro écart sur 4 194 304 pixels. [Test permanent](../../../boot/preparation-a8/test_pixels_regression.py) lancé avant réservation du banc, avec et sans temps, contrôle d'un pixel changé et rejet d'un libellé invalide. La recette rejoue aussi la vraie capture. L'[incident](incident-comparateur.json) reste hors des dix succès.

The initial STANDARD boot reached its verdict. Host code introduced in 11c871f0 shadowed the re module with a local QR import. Offline replay reproduced UnboundLocalError and, after removing just that import, 65,103 false differences. The expected viewport still began at the title two rows below timing. Fixing both yielded zero mismatches across 4,194,304 pixels. Permanent preflight covers timed and earlier displays, altered pixel detection and malformed timing. Replay includes the actual frame. The incident is separate from the ten successes.

Les [quatre planches finales](planches.txt) ont été relues indépendamment par Vision et comparées pixel par pixel, pied compris via le comparateur. Écrans effectivement obtenus 2 048 × 2 048. La géométrie Full HD Spleen 8 × 16 reste testée sur modèle. Même rapport sur QR, QR fragmenté et brut. Le cas haut diffère uniquement au premier enregistrement diagnostic EFI et dans les empreintes qui en dépendent. [Mesures](mesures.md).

All four final sheets passed independent Vision decoding and pixel checks, including the footer via the comparator. Actual guest surfaces were 2,048 × 2,048. Full HD Spleen 8 × 16 geometry remains model-tested. Normal, fragmented and raw sheets agree. The high case differs only in EFI diagnostic record zero and derived hashes. See timing above.

## Ethernet Q35

[Témoins et PCAP / Witnesses and PCAP](ethernet.zip) · [Mesures / Measurements](mesures-reseau.json) · [Acteurs / Actors](acteurs.json)

`lot_ethernet.py --double` puis `--exiger-reseau` positif, 13/13 y compris les refus attendus. Intel 82574L émulé, code invité de laboratoire séparé, pilotes et services Ring 3, paire AF_UNIX privée sans pont ni TAP, aucune sortie Internet. Les captures séparent émissions et livraisons. Les délais incluent l'attente prévue. Aucun ajout réseau.

All 13 passed including expected denials and the positive network gate. Emulated 82574L, separate guest lab build, Ring 3 drivers and services, private AF_UNIX pair without bridging, TAP or Internet. Separate sent and delivered captures. Times include intentional waits. No new network feature.

| Cas / Case | Total | RX | TX | Livrées / Delivered | Pertes TX dès 1 / one-based drops | Reprise PCAP µs / recovery |
|---|---:|---:|---:|---:|---|---|
| Historique relu / archive replay | 930 | 319 | 611 | 608 | 7, 8, 25 | IPv4 2 439 556 |
| suite · 142.244 s | 933 | 319 | 614 | 611 | 7, 8, 25 | IPv4 2 437 463 |
| prolonge · 157.263 s | 2 142 | 642 | 1 500 | 1 496 | 7, 8, 30, 38 | IPv4 2 869 094, IPv6 2 680 187 |

La recette compare directement le candidat précédent 4f137611. Dans suite, une mise à jour de fenêtre TCPv6 de moins. Dans prolonge, neuf de moins en v6 et une de plus en v4. Cela explique les écarts de −1 et −8 trames. Le champ historique ventilation_parent du vérificateur correspond à sa référence fixe. Pour cette comparaison utiliser les deux PCAP explicitement nommés dans la recette.

Direct comparison with 4f137611 accounts for the −1 and −8 frame differences. One fewer TCPv6 window update in suite, nine fewer IPv6 and one more IPv4 update in prolonge. The verifier's historical ventilation_parent field uses a fixed reference. Use the two explicitly named PCAP sets for this comparison.

| Profils / Profiles | Contrôle / Check |
|---|---|
| suite, prolonge, icmp, udp4, msix | Retrait DMA/IRQ avant réemploi CPU de huit pages par cas, masque et PBA MSI-X / Withdrawal before CPU reuse of eight pages per case, MSI-X mask and PBA |
| multi-icmp, multi-faute | Deux domaines, révocations distinctes, quarantaine sur faute / Two domains, separate revocations and fault quarantine |
| dmafaute, irqinattendue, piloteperdu | Confinement et quarantaine sans réemploi / Containment and quarantine without reuse |
| sata, nvme, xhci | Conflit refusé, aucune émission / Conflict denied without transmission |

Le témoin interne est distinct du disque de données virtuel autorisé. La sonde d'acteurs utilise son profil historique. Aucun PHY ALX B0 ou TGP physique qualifié. / Internal witness separate from the authorised virtual data disk. Actor probe uses its historical profile. Neither physical PHY qualified.

## NOVALOGS v2

[Preuves](preuves-natives-v2.zip) · [Relecture](retour-usb.txt) · [Secours](secours-gop.zip) · [Protocole soumis](remise.md)

Huit démarrages sur le seul profil instrumenté. Le dépôt nominal vérifie cinq fichiers, 12 417 octets, 29 secteurs différents, huit synchronisations observées, relecture, marqueur final, empreinte complète et extérieurs intacts. 123,716 ms de la première écriture à la dernière relecture, 173,957 ms de la remise au verdict. Anneaux et arrêt vérifiés, interruptions contrôleur inactives. BME demeure positionné dans la vue terminale, cadres réservés, aucun réemploi déduit. Le refus Ethernet terminal est attendu. Rejeu, expiration, signature, incarnation, emplacement occupé, substitution et échec de synchronisation conservent le secours décodable. Altération et coupure refusées à la relecture. Aucune extension du signataire au physique.

Eight instrumented-profile boots only. Nominal write verified five files, 12,417 bytes, 29 changed sectors, eight observed syncs, readback, final marker, whole digest and unchanged outside space. First write to last readback 123.716 ms, handover to verdict 173.957 ms. Rings and halt verified, controller interrupts inactive. BME remains set in the final view. Frames stay reserved and reuse is unproven. Terminal Ethernet denial is expected. Replay, expiry, signature, incarnation, occupied slot, substitution and sync failure retain readable fallback. Tampering and interruption rejected on readback. No physical signer extension.

## Firmware et limites · Firmware and limits

37 démarrages Q35 avec l'incident (1 + 11 passifs, 3 HHDM, 1 sonde, 13 réseau, 8 USB), 4 ArmVirt. Bancs séquentiels sous verrou. Une copie inactive par campagne et profil, sauf le remplacement unique accordé après vérification et suppression de la première copie passive. PK, KEK, db et dbx contrôlés avant et après chaque démarrage. Originaux vérifiés, copies retirées et verrou libéré. Aucune relance ArmVirt pour l'erreur d'analyse x86. La recette publique vérifie les contrôles archivés. Aucun essai UTM, Secure Boot actif, panne SMP physique, nouvelle injection exhaustive 6B ou accès matériel. Les pointes d'activité entre échantillons, les transactions P2P réelles, les interventions SMM, la durabilité du support et l'état antérieur au noyau restent hors preuve.

37 Q35 boots including the incident (1 + 11 passive, 3 HHDM, 1 probe, 13 network, 8 USB), 4 ArmVirt. Sequential locked benches. One inactive copy per profile and campaign with a single authorised replacement after checking and removing the initial passive copy. PK, KEK, db and dbx checked before and after each boot. Originals verified, copies removed and lock released. No ArmVirt rerun for the x86 analysis failure. Public replay verifies archived checks. No UTM, active Secure Boot, physical SMP fault, exhaustive new 6B injection or hardware run. Between-sample activity, real peer traffic, SMM intervention, medium durability and pre-kernel state remain outside the evidence.
