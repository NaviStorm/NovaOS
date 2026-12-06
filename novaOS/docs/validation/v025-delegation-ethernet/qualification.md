# Qualification · 6 décembre 2026

[Décision](README.md) · [Decision](README.en.md) · [Reproduction](reproduire.md) · [Manifest](construction.json)

## Français

### Attribution PCI

Les [20 traces](delegation.txt) proviennent du parcours noyau sur mémoire simulée. Seul le cas 00 obtient deux lectures des pages 84400000 et 84405000. Le titre fictif et les registres ne décrivent aucun état physique nouveau. Les cas 10 et 18 interrompent la lecture dès la première pose. Aucun résultat stable n’est délivré et le mapping est retiré. Les 17 autres refus ne posent aucune page MAC lors de la demande contestée. En 08, une première consommation réussie précède le rejeu refusé. Les deux ISA doivent produire la même trace.

| Cas | Contrôle | Check |
|---|---|---|
| 01, 02, 12, 14 | Provenance, cache, identité du producteur, absence de délégation | Provenance, cache, principal, absent grant |
| 03, 06, 07, 10, 18 | Carte, clé EFI, incarnation, interruption et changement de clé en cours | Map, EFI key, boot, interrupt and mid-read key change |
| 04, 05, 09, 13, 15 | Dernier octet concurrent, tailles enfant et parent, BDF et identité | Last-byte collision, child and parent sizes, BDF and identity |
| 08, 11, 16, 17, 19 | Rejeu, alias de dernière page, PI contradictoire, exclusion et veto GM107 | Replay, last-page alias, conflicting PI, exclusion and GM107 veto |

### Remise et retrait

Les [tests hôtes](tests-hotes.txt) distinguent le refus sans effet, la quarantaine et la garde fermée. Le test des 18 sources injecte dix anomalies à chacune des onze étapes. Il couvre aussi la perte de réponse à la réservation, l’échec du scellement, les sources manquantes, la substitution d’alias, une réservation simulée du stockage et le rejeu. Le test d’installation froide compte les invocations de la fonction d’écriture. Le témoin vierge en obtient une, les états hérités ou changeants zéro. Le banc TGP refuse notamment gestion concurrente, verrou occupé, IRQ non masquée, activité RX/TX, indices de vidange défavorables et lectures invalides. Ces essais ne mesurent aucun drainage physique.

### Non-régressions

* Darwin ARM64 et x86_64 sous Rosetta donnent les mêmes 20 décisions. Par ISA, 42 tests VT-d, 23 pilotes, 31 parcours, 24 remise et 9 optiques réussissent. Les 25 tests Python des oracles passent. Le générateur ABI confirme 48 sélecteurs. Un premier rejeu ECAM a échoué à la compilation car sa copie isolée omettait le nouveau module. La liste de sources du comparateur a été corrigée et les comparaisons ont été rejouées.
* [Q35](qualification.json) couvre dix démarrages du même témoin, les trois modes, 1/2/4/6/8 CPU, APIC discontinus, fragmentation, QR reconstruits et zéro pixel divergent. Aucun delta des compteurs d’octets écrits ou de FLUSH sur USB, SATA et NVMe entre les bornes. Le onzième démarrage reproduit le refus R02 attendu sur l’ancien noyau. ArmVirt/GICv2 rejoint tous les CPU à 1/2/4/8.
* [HHDM](comparaison.json) reproduit la copie de 180 entrées sur 181 sur l’ancien chemin et de 181 sur les deux corrections. Le [rejeu R05](horloge.txt) retrouve l’expiration au retrait 4 379 sur le témoin fautif et la fin au retrait 4 999 sur le chemin corrigé. Horloge synthétique.
* [Pilotes Ring 3](acteurs.json) sur modèles, six succès et huit refus. [Ethernet Q35](ethernet.zip) sur 82574L émulé, 13 scénarios relus avec `--exiger-reseau`, dont perte du pilote, faute DMA, IRQ inattendue, révocation, quarantaine et refus des cibles protégées. Les [captures](mesures-reseau.json) de l’essai prolongé distinguent 1 492 émissions et 1 488 livraisons. Quatre pertes injectées. Deux reprises mesurées à 2 848 942 et 2 654 483 µs. Aucun accès au réseau physique.
* Les magasins inactifs temporaires ont été contrôlés avant et après chaque démarrage sous verrou puis retirés, originaux vérifiés. Le témoin passif de 4 005 560 320 octets a été reconstruit à l’identique et comparé intégralement. Le noyau actif distinct a aussi été reconstruit et comparé. Les images de laboratoire sont reproductibles et supprimées après vérification. Le manifeste conserve leurs identités. Aucun support physique préparé.

## English

### PCI attribution

The [20 traces](delegation.txt) exercise the kernel reader on simulated memory. Only case 00 reads pages 84400000 and 84405000 twice. The fictional grant and registers provide no new physical observations. Cases 10 and 18 interrupt the first mapping. No stable result is returned and the mapping is removed. The other 17 rejected attempts map no MAC page. Case 08 first consumes a valid grant and then tries to replay it. Both host ISAs must match. See the case table above.

### Handoff and withdrawal

The [host tests](tests-hotes.txt) distinguish clean denial, quarantine and closed custody. The 18-source test injects ten faults at each of eleven stages. Additional cases cover an uncertain reservation, failed seal, missing sources, substituted alias, simulated storage reservation and replay. The cold interlock counts calls to the programming closure. Only the empty control reaches it once. Inherited or changing state yields zero. The TGP harness covers competing management, busy lock, unmasked interrupts, RX/TX activity, adverse drain indications and invalid reads. No physical drain was measured.

### Regressions

* Native Darwin ARM64 and Rosetta x86_64 agree on all 20 decisions. Each ISA passed 42 VT-d, 23 driver, 31 path, 24 handoff and 9 optical tests. All 25 Python oracle tests passed. ABI generation confirms 48 selectors. An initial ECAM comparison failed to compile because its isolated copy omitted the new module. The source list was corrected and comparisons rerun.
* [Q35](qualification.json) covers ten boots of one control image, all three modes, 1/2/4/6/8 CPUs, sparse APIC IDs, fragmentation, reconstructed QR and zero pixel discrepancies. USB, SATA and NVMe write-byte and flush counters stayed unchanged across the measured interval. The eleventh boot reproduced expected R02 on the old kernel. ArmVirt/GICv2 reached full rendezvous at 1/2/4/8 CPUs.
* [HHDM](comparaison.json) reproduced 180 of 181 entries copied on the old path and 181 on both fixes. The [synthetic R05 clock](horloge.txt) reproduced timeout at removal 4,379 on the faulty control and completion at 4,999 on the corrected path.
* [Ring 3 driver models](acteurs.json) produced six successes and eight denials. [Isolated Ethernet](ethernet.zip) used an emulated 82574L. All 13 scenarios passed independent replay with `--exiger-reseau`, including driver loss, DMA fault, unexpected IRQ, revocation, quarantine and protected target denials. [Extended captures](mesures-reseau.json) distinguish 1,492 transmissions and 1,488 deliveries with four injected losses. Two measured recoveries took 2,848,942 and 2,654,483 µs. No physical network access.
* Inactive temporary stores were checked before and after every boot under lock and removed. Originals were verified. The 4,005,560,320-byte passive control was independently rebuilt and compared byte for byte. The separate active kernel was also rebuilt and compared. Reproducible lab images are removed after verification. The manifest preserves identities. No physical media prepared.
