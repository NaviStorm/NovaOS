# Qualification du candidat 66832332 · Qualification results

[FR](README.md) · [EN](README.en.md) · [Recette / Replay](reproduire.md) · [Construction](construction.json) · [SHA-256](SHA256SUMS)

## Origine et portée · Provenance and scope

Base de branche `ccd78628b0c2e969dd0606ac6e4ce4157172b581`, main inchangé `ffb8272289813a784238fc5f5bbea067f9d1795f`. Sources embarquées `5ed7763da0ae53bf3a82e5e6f6cda0a43cb09c06`. Correctifs hôtes `6b4215988d6dc68c2834f2f6ef14d441c3e9c229` (comparaisons) et `ed80beb326e16ebdcdc8265541e5635223b4dafe` (lecteur). Aucun des deux ne change les binaires invités. Utiliser la révision du dossier pour la relecture complète. Les deux constructions indépendantes du candidat ont été comparées par arbre de démarrage et intégralement par octet. La copie d'archive a été relue.

Branch base, unchanged main, guest sources and two host fixes are identified above. Neither host fix changes guest binaries. Use the revision containing this directory for full replay. Independent builds matched throughout both boot trees and byte for byte across both whole images. The archive copy was read back.

## Expérience déterminante · Decisive test

* [Origine](origine.py) et [résultats](lecture.txt). Les 32 DWORD du pont et les 27 de la feuille correspondent aux deux rapports MSI de 14 854 octets de 4f137611. Les deux exécutions du modèle produisent exactement le même [binaire simulé](peg-simulation.bin). Le mot terminal +900, le contexte complet et les valeurs de registre VT-d de ce test sont simulés. Le rapport fictif ne doit jamais alimenter le registre physique.
* Le même inventaire refuse la remise et permet deux lectures sous preuve. Les 19 mutations indépendantes du chemin, des fenêtres, des BAR et de la chaîne refusent les deux unités sans lecture de leurs pages. Une perte de portée spécifique empêche la lecture de cette seule unité. La dérive d'une preuve commune au second passage invalide aussi le premier résultat. Le test compte les mappings et retraits, interdit l'accès au corps privé et change le fabricant de la feuille.
* [Input provenance](origine.py) and [results](lecture.txt). All 32 bridge and 27 endpoint DWORDs match both 14,854-byte MSI reports from 4f137611. Both model runs emit the same [simulated binary](peg-simulation.bin). The terminal +900 word, full environment and VT-d register values in this test are simulated. Keep this record out of the physical register.
* The same inventory denies handover and permits two proven CPU reads. Each of 19 independent path, window, BAR and chain faults denies both engines without touching either page. A missing individual scope prevents just that read. Shared evidence drift during the second observation invalidates the first too. Tests count mappings and removals, forbid private body access and change endpoint vendor.

## Non-régressions · Regression tests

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

Les deux ISA hôtes ont aussi exercé PCIe, DPC, VC/MFVC, SR-IOV, VSEC, RCRB, instabilité, alias, ACS décalé, versions mixtes et exclusions EFI/PI. Voir [les projections](hotes-bar.json), [les capacités](capacites.md) et [la population](population.md). Le rejeu historique partiel MSI reste refusé sans fin de chaîne. Le témoin positif distinct ajoute cette donnée. Q35 ne modélise pas la route PEG de Skylake. La non-régression Q35 vérifie précisément le maintien de son refus.

Both host ISAs exercised PCIe, DPC, VC/MFVC, SR-IOV, VSEC, RCRB, instability, aliases, shifted ACS, mixed versions and EFI/PI exclusions. See the [projections](hotes-bar.json), [capabilities](capacites.md) and [population](population.md). Historical partial MSI replay still fails with no proven tail. The separate positive fixture supplies that input. Q35 lacks Skylake PEG routing and must continue to deny access.

Les [quatre planches finales](planches.txt) ont été relues indépendamment par Vision et comparées pixel par pixel, pied compris via le comparateur. Écrans effectivement obtenus 2 048 × 2 048. La géométrie Full HD Spleen 8 × 16 reste testée sur modèle. Même rapport sur QR, QR fragmenté et brut. Le cas haut diffère uniquement au premier enregistrement diagnostic EFI et dans les empreintes qui en dépendent. Le rapport courant et le brut donnent `1ee1fbdb…`, le cas haut `46e02e25…`. Chaque série doit être reconstruite séparément.

All four final sheets passed independent Vision decoding and pixel checks, including the footer via the comparator. Actual guest surfaces were 2,048 × 2,048. Full HD Spleen 8 × 16 geometry remains model-tested. Normal, fragmented and raw sheets agree. The high case differs only in EFI diagnostic record zero and derived hashes. Reconstruct each capture independently.

## Incidents des outils et contrôles permanents · Tool failures and permanent checks

La première comparaison DPC après les démarrages n'a pas compilé. Les comparateurs isolés oubliaient lecture_cpu.rs, nouvelle dépendance du lecteur. Le différentiel ECAM mélangeait en outre un harnais moderne avec une interface ancienne. Les scripts prennent les modules adaptés. ECAM fige le même stimulus issu de 5ad1f524 et adapte uniquement le harnais. Le [résultat](ecam.txt) reproduit le refus de 35f5155e à la borne 88 et l'acceptation actuelle des deux bornes 88 et 255. Reprise hors VM dès le comparateur, sans autre magasin.

Le premier lecteur v3 acceptait à tort une terminaison DVSEC interdite par le noyau. Il vérifie désormais aussi le type et la version de la suite. Douze altérations avec SHA recalculé sont refusées sur chaque export. Le cas marqué skipped dans l'appel autonome de tests-hotes.txt exige une annexe. Les [deux appels avec annexe](lecture.txt) passent chacun les huit tests. Le lecteur autonome NOVALOGS a été reconstruit, comparé et vérifié avec les mêmes preuves. Les anciennes annexes restent lisibles.

The first post-boot DPC comparison failed to compile. Isolated harnesses omitted the reader's new lecture_cpu.rs dependency. ECAM also mixed a modern harness and an earlier interface. The scripts now select the right modules. ECAM pins the same stimulus from 5ad1f524 and adapts only the harness. [Results](ecam.txt) reproduce the 35f5155e rejection at bus 88 and current acceptance of both 88 and 255. Replay resumed at the comparison with no additional guest or firmware copy.

The initial v3 reader accepted a DVSEC tail the kernel would reject. It now checks subsequent type and version too. Twelve altered records with recomputed hashes fail on each export. The one conditional skip in standalone tests-hotes.txt needs an appendix. [Both runs with that input](lecture.txt) passed all eight tests. The standalone NOVALOGS reader was rebuilt, compared and verified with the same evidence. Older appendices remain readable.

Sur le démarrage QR normal, Zstd prend 18 253 µs et le rendu 41 773 µs pour 7 677 octets ramenés à 1 970. STANDARD relève 738 poses et retraits, zéro lecture VT-d, faute de décodeur Q35 indépendant. Les durées inclusives du [journal](qualification.json) peuvent se recouvrir. Ces observations sous émulation ne permettent aucune extrapolation à la durée sur MSI.

The normal QR run spent 18,253 µs in Zstd and 41,773 µs rendering, compressing 7,677 bytes to 1,970. STANDARD recorded 738 mappings and removals and zero VT-d reads because Q35 lacks the independent decoder. [Inclusive timings](qualification.json) may overlap. Emulation cannot predict MSI latency.

## Ethernet Q35

[Témoins et PCAP / Witnesses and PCAP](ethernet.zip) · [Mesures / Measurements](mesures-reseau.json) · [Acteurs / Actors](acteurs.json)

`lot_ethernet.py --double` puis `--exiger-reseau` positif, 13/13 y compris les refus attendus. Intel 82574L émulé, code invité de laboratoire séparé, pilotes et services Ring 3, paire AF_UNIX privée sans pont ni TAP, aucune sortie Internet. Les captures séparent émissions et livraisons. Les délais incluent l'attente prévue. Aucun ajout réseau.

All 13 passed including expected denials and the positive network gate. Emulated 82574L, separate guest lab build, Ring 3 drivers and services, private AF_UNIX pair without bridging, TAP or Internet. Separate sent and delivered captures. Times include intentional waits. No new network feature.

| Cas / Case | Total | Vers invité / RX | TX | TX livrées / delivered | Pertes TX dès 1 / one-based drops | Reprise PCAP µs / recovery |
|---|---:|---:|---:|---:|---|---|
| Historique relu / archive replay | 930 | 319 | 611 | 608 | 7, 8, 25 | IPv4 2 439 556 |
| suite · 142.235 s | 931 | 319 | 612 | 609 | 7, 8, 25 | IPv4 2 440 091 |
| prolonge · 157.244 s | 2 148 | 642 | 1 506 | 1 502 | 7, 8, 30, 38 | IPv4 2 873 713, IPv6 2 692 514 |

La recette compare aussi directement les captures à 99d5bb00. Les différences de décompte se concentrent sur les acquittements qui augmentent la fenêtre TCP à séquence et acquittement constants. Deux de moins en IPv6 dans suite. Deux de plus en IPv4 et quatre de plus en IPv6 dans prolonge. La référence interne fixe du vérificateur est distincte.

Replay also compares both captures directly with 99d5bb00. Count differences are confined to window increases with unchanged sequence and acknowledgement. Two fewer IPv6 updates in suite. Two more IPv4 and four more IPv6 updates in prolonge. The verifier also has its own fixed historical baseline.

| Profils / Profiles | Contrôle / Check |
|---|---|
| suite, prolonge, icmp, udp4, msix | Retrait DMA/IRQ avant réemploi CPU de huit pages par cas, masque et PBA MSI-X / Withdrawal before CPU reuse of eight pages per case, MSI-X mask and PBA |
| multi-icmp, multi-faute | Deux domaines, révocations distinctes, quarantaine sur faute / Two domains, separate revocations and fault quarantine |
| dmafaute, irqinattendue, piloteperdu | Confinement et quarantaine sans réemploi / Containment and quarantine without reuse |
| sata, nvme, xhci | Conflit refusé, aucune émission / Conflict denied without transmission |

Le témoin interne est distinct du disque de données virtuel autorisé. La sonde d'acteurs utilise son profil historique. Aucun PHY ALX B0 ou TGP physique qualifié. / Internal witness separate from the authorised virtual data disk. Actor probe uses its historical profile. Neither physical PHY qualified.

## NOVALOGS v2

[Preuves](preuves-natives-v2.zip) · [Relecture](retour-usb.txt) · [Secours](secours-gop.zip) · [Protocole soumis](../v025-confinement/remise.md)

Huit démarrages du profil instrumenté distinct. Dépôt nominal BOT de cinq fichiers, 12 417 octets utiles, 29 secteurs modifiés, huit synchronisations, marqueur publié en dernier, relecture et contrôle intégral des secteurs extérieurs. Délai observé de 108,478 ms entre première écriture et dernière relecture. Arrêt contrôlé, interruptions du contrôleur inactives. BME reste positionné et les cadres restent réservés. Aucun réemploi déduit. Le refus Ethernet terminal est attendu. Les sept refus (rejeu, expiration, signature, incarnation, emplacement occupé, substitution et échec de synchronisation) conservent le secours QR décodable. Les altérations et coupures sont refusées à la relecture. Aucun transfert de cette autorité au physique.

Eight separate instrumented-profile boots. Nominal BOT export verified five files, 12,417 useful bytes, 29 changed sectors, eight syncs, marker published last, readback and full outside-sector integrity. First write to final readback took 108.478 ms. Controlled halt, controller interrupts inactive. BME remains set and frames stay reserved. No reuse inferred. Terminal Ethernet denial is expected. Replay, expiry, signature, incarnation, occupied slot, substitution and sync failure preserve decodable QR fallback. Tampering and interrupted writes fail readback. No physical delegation follows.

## Magasins et limites · Firmware stores and limits

36 démarrages Q35 (11 passifs témoin inclus, 3 HHDM, 1 sonde d'acteurs, 13 Ethernet, 8 NOVALOGS) et 4 ArmVirt. Bancs séquentiels sous verrou partagé, une copie inactive par campagne et profil. Contrôle de PK, KEK, db et dbx avant et après chaque démarrage, intégrité des originaux, suppression des copies et restitution du verrou. [Contrôle croisé](verifier_dossier.py). Le banc ne mesure aucune E/S des PC physiques et ne démontre pas le confinement d'un périphérique réel.

36 Q35 boots (11 passive including control, 3 HHDM, 1 actor probe, 13 Ethernet, 8 NOVALOGS) and 4 ArmVirt boots. Sequential shared-lock campaigns, one inactive copy per campaign and profile. PK, KEK, db and dbx checked around each boot, originals verified, copies removed and lock released. [Cross-check](verifier_dossier.py). No physical PC I/O measured or real device containment demonstrated.
