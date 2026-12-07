# Qualification du candidat passif · Passive candidate qualification

[Rapport FR](README.md) · [English report](README.en.md) · [Commandes / Commands](reproduire.md) · [Manifeste / Manifest](SHA256SUMS)

| Identité / Identity | Valeur / Value |
|---|---|
| Base main | `e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9` |
| Code du candidat / Candidate code | `36aa71af2bae70c97cb6ed1babb51514ac9b7829` |
| Banc ECAM / ECAM harness | `7e7e8df589c7a80b3450368d82e623f53029b261` |
| Vérificateurs / Verifiers | `275fc5f5723aadcae652faca5c4be4727775643b` |
| Archive privée / Private archive | `OS-archives/v025-bar0-natif/novaos-passif.img` |
| Octets / Bytes | 4 005 560 320 |
| SHA-256 | `ee12de577dee6695681d22dd4ce5b5ce7b8c92b458e323e038aedec84db71e57` |

Deux constructions dans des sorties distinctes sur le même hôte et avec la même chaîne d’outils. Les quatre composants, les deux images complètes et leurs SHA-256 concordent. L’archive a été relue. Le profil réseau actif utilise un ELF distinct, lui aussi reconstruit et comparé après retrait des symboles. Les correctifs du banc et des vérificateurs ne changent aucun binaire embarqué. [Construction](construction.json) · [Pile](pile.txt) · [ABI](abi.txt).

Two builds in separate output directories on the same host and toolchain. All four stage files, complete images and SHA-256 digests match. The archive was read back. The active network profile uses a separate ELF, also rebuilt and compared after stripping. Harness and verifier fixes change no shipped binary.

## Portée des preuves · Evidence scope

| Contrôle / Check | Résultat | Result |
|---|---|---|
| [Hôtes / Hosts](tests-hotes.txt), [six unités / six units](unites.txt) | Par ISA Darwin arm64 native et x86_64 sous Rosetta, 45 tests VT-d, 27 pilotes et 36 parcours. Six profils historiques rejoués sans octroi. 48 sélecteurs inchangés. | Per Darwin ISA, native arm64 and translated x86_64, 45 VT-d, 27 driver and 36 path tests. Six historical profiles replayed without grants. All 48 selectors preserved. |
| [Chargeur / Loader](protection.txt), [EBS](reessai.txt) | Tables synthétiques à quatre et cinq niveaux, huit corruptions, W+X, collision et débordement. Réessai EFI avec carte agrandie, erreur, épuisement et version inconnue. | Synthetic four- and five-level tables, eight corruptions, W+X, overlap and overflow. EFI retry with growth, error, exhaustion and unknown version. |
| [BAR0](delegation.txt) | 32 cas identiques sur les deux ISA. Le cas 20 lit huit mots sous garde simulée. Le 00 conserve la double lecture coopérative. Les 30 autres refusent, dont absence de garde (14), perte en cours de lecture (26), conflit final (29), alias dernière page (30). | Same 32 cases on both ISAs. Case 20 reads eight words under a simulated guard. Case 00 retains cooperative double sampling. The other 30 deny access, including absent guard (14), loss during access (26), final conflict (29) and last-page alias (30). |
| [Q35 / ArmVirt](qualification.json), [traces](traces.zip) | Dix démarrages du candidat x86_64, STANDARD et deux QR, 1/2/4/6/8 CPU selon profil, fragmentation, pixels, EBS1, 738 retraits vérifiés par démarrage, zéro incertain. Aucun pilote actif. Compteurs écriture et FLUSH USB, SATA, NVMe inchangés. Témoin historique R02 refusé comme attendu. ArmVirt GICv2, rendez-vous complets à 1/2/4/8 CPU. | Ten x86_64 candidate boots across STANDARD and both QR modes, 1/2/4/6/8 CPUs by profile, fragmentation, pixels, EBS1, 738 verified withdrawals per boot, none uncertain. Zero active drivers. USB/SATA/NVMe write and flush counters unchanged. Expected historical R02 rejection. ArmVirt GICv2 full rendezvous at 1/2/4/8 CPUs. |
| [R05](horloge.txt) | Horloge simulée identique au témoin historique sur deux ISA. L’ancien seuil échoue à 4 379 retraits, le parcours corrigé termine à 4 999. | Deterministic clock replay matches historical evidence on both ISAs. Old threshold fails at 4,379 withdrawals, corrected path completes 4,999. |
| [Ring 3](acteurs.json) | Un invité distinct, mêmes ELF pilotes. Six parcours sur modèles à 288 trames chacun et huit refus, restitution CPU. | Separate guest, matching driver ELFs. Six model runs of 288 frames each and eight denials with CPU resources returned. |

Le banc ECAM copiait une liste fixe de modules et omettait les deux nouveaux lecteurs. Sa compilation a échoué avant comparaison. La liste corrigée et le rejeu différentiel sont conservés. Le vérificateur comparait aussi le dossier précédent aux sources courantes. Le [contre-test](contre_epreuve.py) vérifie désormais les empreintes historiques exactes et rejette deux mutations. Le candidat courant reste lié à ses propres sources.

The ECAM harness copied a fixed module list and missed both new readers. Compilation failed before comparison. The corrected list and differential replay are retained. The verifier also compared the previous evidence with current sources. The [negative test](contre_epreuve.py) now checks exact historical hashes and rejects two mutations. The current candidate still requires its own sources.

## Mémoire et réseau · Memory and network

[Comparaison HHDM](comparaison.json) · [Captures réseau / Network captures](ethernet.zip) · [Mesures / Measurements](mesures-reseau.json) · [Vérification / Verification](verification.txt)

Sur trois démarrages HHDM, le témoin ancien copie 180 entrées sur 181 et manque la dernière à 4 Gio. Les deux variantes corrigées copient 181/181. Le Q35 passif refuse sa DRHD et ne mesure donc aucune PMR physique. L’observation EBS1 apparaît une fois par démarrage du nouveau candidat. L’architecture ArmVirt exerce le démarrage et le SMP. Les essais VT-d actifs concernent uniquement Q35.

Across three HHDM boots the old control copies 180 of 181 entries, missing the last at 4 GiB. Both corrected variants copy 181/181. Passive Q35 rejects its DRHD and supplies no physical PMR measurement. EBS1 appears once per new candidate boot. ArmVirt covers boot and SMP. Active VT-d tests are Q35 only.

**13/13 verdicts attendus avec `--exiger-reseau` · 13/13 expected outcomes with mandatory network verification.** Intel 82574L émulé, pair AF_UNIX isolé, aucune liaison externe. Deux scénarios de trafic, ICMP, UDP4, MSI-X, multi-ICMP, faute voisine, faute DMA, IRQ inattendue, perte du pilote et trois témoins SATA, NVMe, xHCI. Les refus attendus et la quarantaine font partie de la réussite. La relecture refuse 319 réponses altérées et la substitution entre captures.

Emulated Intel 82574L, isolated AF_UNIX peer, no external connection. Two traffic runs, ICMP, UDP4, MSI-X, multiple-domain ICMP, neighbour fault, DMA fault, unexpected IRQ, driver loss and three SATA, NVMe and xHCI controls. Expected denials and quarantine count as successful outcomes. Replay rejects 319 mutated replies and cross-capture substitution.

| Scénario / Run | Trames totales / Total | TX invité / Guest TX | Livrées au pair / Delivered | Vers invité / To guest | Silence final / Final quiet window |
|---|---:|---:|---:|---:|---:|
| Référence rejouée / Baseline replay | 930 | 611 | 608 | 319 | 124 000 ms |
| Prolongé / Extended | 2 128 | 1 486 | 1 482 | 642 | 124 007 ms |

Les écarts TX correspondent aux pertes injectées. La reprise de référence est observée à 2 431 ms. Le scénario prolongé reprend en IPv4 et IPv6. Les durées décrivent le banc émulé. Dans udp4/controle.json, QMP observe GSTS nul puis 40000000 avec racine dormante, enfin c7000000 avec racine distincte et FSTS nul. Les compteurs SATA restent nuls et huit cadres sont réemployés côté CPU après retrait. Cette transition valide la primitive dans son profil isolé. Le raccord à 18 sources est testé séparément sur modèle, y compris l’interruption à chaque frontière.

TX differences match injected losses. Baseline recovery was observed at 2,431 ms. The longer run recovered on IPv4 and IPv6. Timings describe the emulated bench. In udp4/controle.json QMP observes zero GSTS, then 40000000 with a dormant root, then c7000000 with a distinct root and zero FSTS. SATA counters stay zero and eight frames are reused by the CPU after withdrawal. This validates the primitive in its isolated profile. The 18-source composition is separately model-tested, including interruption at every boundary.

Campagnes sous verrou partagé NovaOS, une copie inactive par campagne et profil, contrôles PK/KEK/db/dbx avant et après démarrage, copies retirées, originaux préservés. Aucun démarrage physique, aucune écriture de clé, aucun transfert réel TGP/ALX ou remplacement de FED91000. Les essais ne qualifient ni une continuité DMA physique ni une activation A8. Aucun changement d’API publique, de service IPC ou de format disque.

Campaigns used the common NovaOS lock and one inactive copy per campaign and profile. PK/KEK/db/dbx were checked before and after boots, copies removed and originals preserved. No physical boot, USB preparation, real TGP/ALX traffic or FED91000 replacement. Neither continuous physical DMA protection nor A8 activation is qualified. No public API, IPC service or disk format change.
