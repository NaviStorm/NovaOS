# Qualification du candidat 4f137611 · Candidate verification

[FR](README.md) · [EN](README.en.md) · [Reproduction](reproduire.md) · [Construction](construction.json) · [Empreintes / Digests](SHA256SUMS)

Sources `73c5fb6f05c5a4ef4efe712289d3d08c191f05d1`, campagne du 5 décembre 2026. Preuves nouvelles ci-dessous sauf témoins historiques désignés. / Sources as above, 5 December 2026. New runs except where explicitly marked historical.

## Démarrage, attribution et erreurs / Boot, attribution and faults

| Contrôle / Check | Résultat / Result | Preuves / Evidence |
|---|---|---|
| Image passive / passive image | Deux constructions séparées, quatre fichiers identiques, images identiques par comparaison intégrale, archive relue. / Two independent build directories, four identical staged files, byte comparison of both images, archived copy verified. | [Construction](construction.json) |
| Q35 | 10/10 démarrages du candidat, trois entrées. 1, 2, 4, 6, 8 CPU, xAPIC et x2APIC, cartes fragmentées et APIC discontinus 0/2/4/6 et 0/1/2/4/5/6. / All three entries passed across the matrix, including fragmented maps and sparse IDs. | [Résultats / Results](qualification.json), [traces](traces.zip) |
| R02 | Ancien témoin Occupied reproduit séparément. Contre-épreuve Missing à 4 Gio avec la copie historique du HHDM, 180 entrées sur 181. Chemins corrigé et compact 181/181. / Separate historical Occupied and Missing controls. Both corrected paths preserve all 181 entries. | [Comparaison](comparaison.json), [avant / before](hhdm-ancienne.png), [après / after](hhdm-corrigee.png), [compact](hhdm-compacte.png) |
| R05 | Pas de R05 sur le candidat. Prologue du compresseur contrôlé sur les deux ELF, 76 264 octets hors registres sauvegardés. Témoin de pile 196 608 intact sur le secours comprimé, dont sept refus USB. / No candidate R05. Both ELF prologues checked. Stack sentinel intact across compressed fallback including all seven USB denials. | [Pile / Stack](pile.txt), [secours / fallback](retour-usb.txt) |
| PCI, MMIO, VT-d | 9/9 fonctions Q35, 738 retraits RO/NX/UC vérifiés par démarrage passif, zéro incertain, zéro pilote actif. Refus attendu faute de décodeur indépendant. / Expected unit denial, no independent decoder. Nine functions and 738 verified temporary unmaps per passive boot, no uncertain removal or active driver. | [Écran / Screen](standard.png), [détails / details](materiel.md) |
| Supports / media | Contrôles d'intégrité USB et témoins SATA/NVMe dans la fenêtre passive. Deux séries de six altérations GPT/FAT refusées en vues privées. / USB and SATA/NVMe witness integrity checked in the passive interval. Six GPT/FAT corruptions rejected on each of two private views. | [Tests](tests-hotes.txt), [NOVALOGS](usb.md) |
| Écran / display | Spleen inchangée. Quatre planches Q35 relues par Vision et comparaison des pixels. 7 677 octets, 2 QR comprimés ou 5 bruts. / Unchanged Spleen. Vision and pixel comparison on four Q35 sheets. 7,677 bytes in two compressed or five raw symbols. | [QR](qr.png), [fragment](qr_fragment.png), [haut / high](qr_haut.png), [brut / raw](qr_brut.png), [mesures / measurements](planches.txt) |
| ArmVirt | Prévol GICv2, 1/2/4/8 vCPU, rendez-vous SMP et protection du code validés. / GICv2 preflight, four SMP runs with rendezvous and read-only code checked. No Intel hardware inference. | [arm](qualification.json) |
| Darwin et ABI / Darwin and ABI | ARM64 natif et x86_64 sous Rosetta, EFI, 29 tests du parcours natif par ISA, huit contrôles optiques avec producteur par ISA, 25 oracles réseau, 48 sélecteurs inchangés. / Both host ISAs, EFI, 29 native path tests and eight producer/reader checks per ISA, 25 network oracles, 48 unchanged selectors. | [Hôtes / Hosts](tests-hotes.txt), [différentiels / differentials](hotes-bar.json) |

Le test optique autonome sans variable NOVA_ANNEXE ignore un cas. Les deux passages avec le binaire de chaque producteur exécutent ce cas (8/8 chacun). Les planches standard et fragmentée donnent les mêmes octets que la brute. Le cas haut diffère dans un enregistrement diagnostic EFI et ses empreintes dérivées, sans différence des observations natives. Les écrans invités de ce lot sont à 2048 × 2048. Le test de police couvre aussi la géométrie Full HD. L'ancienne panne R05 à la page 22/32 est relue sur archive. La faute de pile de compression de l'[ancien intermédiaire](../v025-collecte-groupee/qualification.md) n'est pas réintroduite. Aucun nouvel essai UTM, injection de panne SMP 6B ou essai physique. L'émulation ne reproduit ni l'allocateur OEM ni les chemins pair à pair du MSI.

The standalone reader skips one test without NOVA_ANNEXE. Both per-ISA runs supply the producer output and pass all eight. Standard and fragmented QR payloads match the raw one. The high case differs in one EFI diagnostic record and derived hashes, with identical native observations. Guest sheets here are 2048 × 2048. Font tests also cover Full HD. The old page 22/32 R05 evidence was replayed offline. The earlier intermediate compression stack fault was not reintroduced. No new UTM run, 6B SMP fault injection or physical boot. Emulation cannot establish OEM allocator identity or MSI peer routing.

### Rejeu des refus / Denial replay

- [Producteur EFI](../../../boot/preparation-a8/test_ressources_efi.c) et [parcours noyau](../../../boot/preparation-a8/parcours_natif_tests.rs). La plage et les attributs de la photo 5689, avec le seul bit image, refusent avant mapping MCH. Les producteurs identifiés, cartes complètes, décodeurs, valeurs VT-d et succès des quatre unités sont **simulés**. Un titre invalide, une portée erronée, un recouvrement même en fin d'étendue ou un regroupement EFI incomplet échouent. Le test surveille les pages effectivement lues. Un voisin regroupé ne devient pas une cible de lecture. Les deux profils DPC, VC/MFVC et le veto GM107 restent vérifiés.
- Deux erreurs de préparation des tests ont été corrigées. Les fonctions factices DXE et pont pouvaient occuper la même plage de code, ce qui rendait l'identification ambiguë. Le témoin les sépare. Une fixture optique donnait un segment PCI différent de l'affectation déclarée. Le lecteur l'a rejetée et la fixture positive a été corrigée. Aucun assouplissement des contrôles.
- The measured 5689 range and attributes with only the image bit fail before an MCH mapping. Identified producers, complete maps, decoder values, VT-d registers and positive four-unit paths are **synthetic**. Wrong titles or scopes, even a trailing overlap and incomplete EFI aggregation fail. Tests check actual page reads including no neighbour read from aggregation. Both DPC profiles, VC/MFVC and the GM107 veto remain covered.
- Two fixture errors were fixed. Mock DXE and bridge code ranges could overlap and cause ambiguous attribution. They now occupy separate ranges. An optical fixture supplied a segment inconsistent with its declared assignment. The reader rejected it. The positive input was corrected without relaxing checks.

## Ethernet Q35

[Captures et décisions / Captures and decisions](ethernet.zip) · [Mesures / Measurements](mesures-reseau.json) · [Sonde / Probe](acteurs.json)

`lot_ethernet.py --double`, puis `--exiger-reseau` positif. **13/13**, refus attendus compris. Binaire distinct, 82574L émulé, lien privé AF_UNIX, aucun TAP, pont ou accès réseau extérieur. **13/13** passed including expected denials. Separate emulated 82574L profile over private AF_UNIX, no TAP, bridge or outside connectivity.

| Cas / Case | Total | RX | TX émis / sent | TX livrés / delivered | Perdus, indice dès 1 / dropped, one-based | Reprise mesurée / observed recovery |
|---|---:|---:|---:|---:|---|---|
| Historique relu / offline baseline | 930 | 319 | 611 | 608 | 7, 8, 25 | IPv4 2 439 556 µs |
| suite | 934 | 319 | 615 | 612 | 7, 8, 25 | IPv4 2 447 753 µs |
| prolonge | 2 150 | 642 | 1 508 | 1 504 | 7, 8, 30, 38 | IPv4 2 855 966 µs, IPv6 2 670 372 µs |

Durées observées 142,237 s et 157,336 s, y compris les délais des scénarios. Les PCAP distinguent émission et livraison. Par rapport à 3415574c, les écarts de nombre de trames se retrouvent dans les mises à jour de fenêtre TCP. La suite en ajoute une en IPv4 et trois en IPv6. Le profil prolongé en compte trois de moins en IPv4 et quatre de moins en IPv6. Les nombres de segments de données restent identiques. La clé historique `ventilation_parent` de l'oracle désigne v025-dpc-vsec. La recette calcule aussi le différentiel direct avec 3415574c.

Observed scenario times including waits were 142.237 and 157.336 seconds. Separate PCAPs cover emission and delivery. Against 3415574c the differing packet counts are accounted for by window updates. The short run adds one IPv4 and three IPv6 updates. The long run has three fewer IPv4 and four fewer IPv6 updates. Data segment counts match. The verifier's historical `ventilation_parent` field refers to v025-dpc-vsec. The recipe also compares the immediate predecessor.

| Profils / Profiles | Contrôle / Check |
|---|---|
| suite, prolonge, icmp, udp4, msix | Retrait DMA/IRQ avant réemploi CPU de huit pages par cas. Masque MSI-X et PBA contrôlés. / DMA and IRQ teardown before CPU reuse of eight pages per case. MSI-X mask and PBA checked. |
| multi-icmp, multi-faute | Deux domaines et révocations distinctes, quarantaine en faute. / Separate domains and revocations, quarantine on fault. |
| dmafaute, irqinattendue, piloteperdu | Confinement, quarantaine, zéro réemploi. / Containment, quarantine, no reuse. |
| sata, nvme, xhci | Conflit détecté, zéro émission. / Conflicting state denied before transmission. |

Le témoin interne protégé est distinct du disque de données virtuel autorisé dans le profil multi-domaines. La sonde d'acteurs réutilise son noyau historique et vérifie les ELF des pilotes. Les modèles ALX B0 et Intel TGP ne mesurent ni PHY réel ni remise physique. Aucun nouveau service réseau.

The protected internal witness is separate from the permitted virtual data disk used by the multi-domain profile. The actor probe reuses its historical kernel and checks driver ELFs. ALX B0 and Intel TGP models establish neither physical handoff nor PHY operation. No network feature was added.

## Magasins et intégrité / Stores and integrity

36 démarrages Q35 (11 passifs dont un témoin antérieur, 3 comparaisons HHDM, 1 sonde, 13 réseau et 8 NOVALOGS) et 4 ArmVirt. Bancs séquentiels sous verrou partagé. Chaque campagne a utilisé une seule copie inactive par profil, vérifié PK, KEK, db et dbx avant et après chaque démarrage, contrôlé les originaux et retiré ses copies. Verrou libéré. [Contrôle croisé](verifier_dossier.py). La comparaison octet par octet s'applique au candidat passif. Les défis frais et les délais du laboratoire peuvent varier.

36 Q35 boots (11 passive including one earlier control, 3 HHDM comparisons, 1 actor probe, 13 network, 8 NOVALOGS) and 4 ArmVirt boots. Sequential benches under the shared lock. Each campaign used one inactive copy per profile, checked PK, KEK, db and dbx around each boot, verified originals and removed copies. Lock released. Byte identity applies to the passive candidate. Fresh lab challenges and timings can vary.
