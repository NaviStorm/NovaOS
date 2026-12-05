# Remise xHCI et dépôt NOVALOGS · Handoff and persistence

[FR](README.md) · [EN](README.en.md) · [Transport et alternatives / Alternatives](../v025-collecte-groupee/usb.md) · [Preuves / Evidence](preuves-natives-v2.zip) · [Pixels](secours-gop.zip) · [Relecture / Readback](retour-usb.txt)

## Deux profils distincts / Two separate profiles

**Candidat commun passif.** Le chemin déclaré par le chargeur, les cartes PI, les affectations DMAR et les éventuels obstacles locaux sont désormais corrélables après coup sur le Mac. Le noyau conserve seulement des observations. Un veto PCI global ou un retrait douteux interdit aussi la lecture de contrôle xHCI. Sur Q35 passif, le nouveau lecteur retrouve le contrôleur déclaré 00:02.0, le port et l'interface bruts 0/0, un LUN non établi, 7 823 360 secteurs de 512 octets, la DRHD déclarée FED90000 et l'obstacle « contextes ou interruption herites ». Le décodeur VT-d indépendant manque. Zéro droit d'écriture. Ce résultat n'identifie le port d'aucun PC physique.

**Common passive candidate.** The boot path can now be correlated offline with PI maps, declared DMAR assignments and local blockers. Evidence only. A global PCI veto or uncertain unmap also blocks xHCI inspection. Passive Q35 reports controller 00:02.0, raw port/interface 0/0, unproven LUN, 7,823,360 sectors of 512 bytes, declared unit FED90000 and inherited contexts or interrupt. No independent VT-d decoder, no write authority. This gives no port identity for either physical PC.

**Laboratoire instrumenté.** Le binaire distinct réutilise le reçu Ed25519 v2 du laboratoire après EBS, le défi frais, le lien au noyau, à l'incarnation, au port, aux tables, aux pages et aux étendues préallouées. Le banc et le gardien NBD peuvent y attester l'identité, interdire la substitution et contrôler les commandes. Le reçu 6C historique reste distinct. Aucun secret dans le dépôt. Aucun transfert possible de cette autorité aux PC.

**Instrumented lab.** A separate build uses the lab-only post-EBS Ed25519 v2 receipt bound to a fresh challenge, kernel, incarnation, port, tables, pages and preallocated extents. The bench and NBD guard can establish identity, prevent substitution and monitor commands here. The historical 6C receipt stays separate. No private key is distributed. This authority cannot be used on physical PCs.

## Mesure nominale / Nominal run

| Ordre / order | Fichier / file | Octets utiles / useful bytes | LBA modifiés inclus / modified inclusive |
|---:|---|---:|---|
| 1 | RAPPORT.JSON | 4 095 | 70706–70713 |
| 2 | JOURNAL.TXT | 1 700 | 70770–70773 |
| 3 | COLLECTE.BIN | 6 142 | 70898–70909 |
| 4 | MANIFEST.JSON | 164 | 72947–72950 |
| 5 | SHA256SUMS | 316 | 72951 |

- SHA-256 avant / before `5c5e20b36f51fabe795dcc0e25ef0a92fb847ee07fb8af5a5fcb50b1c4679ccb`
- SHA-256 après / after `abb4b3257b85d674da780932d4caca95ad99a4facac14b83e3e7c6f70484d6f9`
- SHA-256 collecte / payload `df9e770e643271c283d888ddaa97f643f93c3a0e0c84002a0ea3fe5ff769696e`

12 417 octets utiles. Huit séquences BOT WRITE(10), SYNCHRONIZE CACHE(10) acquitté et READ(10) avec comparaison. Huit synchronisations côté gardien. 29 secteurs, soit 14 848 octets. Premier WRITE à dernière relecture en 114,005 ms, remise au verdict en 161,446 ms sur ce seul passage émulé. Reconstruction de l'intégralité du disque à partir des écritures observées. Aucun autre secteur modifié. Contrôle des témoins internes, des anneaux, de l'arrêt et des interruptions. Pages conservées réservées. Aucune preuve de réemploi physique. Le marqueur est écrit en dernier. Les empreintes détectent une incohérence, sans authentifier un support hostile.

12,417 useful bytes in eight BOT WRITE(10), acknowledged SYNCHRONIZE CACHE(10), READ(10) and compare sequences. Eight guard synchronisations, 29 sectors or 14,848 bytes. First write to last readback took 114.005 ms, handoff to verdict 161.446 ms in this single emulated run. Replay rebuilds the whole disk using only observed writes. All other sectors are unchanged. Checks cover internal witnesses, rings, halt and interrupts. Pages remain reserved. Physical reuse is unproven. The marker comes last. Hashes detect inconsistency and cannot authenticate hostile media.

Rejeu, expiration, altération de signature, autre incarnation, emplacement occupé et substitution refusés sans écriture native. Échec du premier FLUSH après une écriture injecté séparément. Emplacement interrompu, aucun marqueur valide. Les sept planches fixes relues depuis les pixels donnent la même collecte que le dépôt nominal. Le lecteur refuse également l'altération et la coupure hors ligne.

Replay, expiry, invalid signature, different incarnation, occupied slot and substitution all fail without native writes. A separate failure of the first flush follows one write. The slot remains interrupted with no valid marker. All seven static sheets decoded from pixels match the nominal report. The offline reader also rejects corruption and interruption.

## Conditions de passage sur PC / Physical prerequisites

1. Prouver la continuité du support réellement amorcé après EBS, contrôleur, port physique et intermédiaires, interface, LUN, génération, absence de remplacement. Une étiquette, une géométrie ou un GUID sont copiables. / Bind the actual boot device continuously across EBS, including controller, physical path and hubs, interface, LUN, generation and absence of replacement. Labels, geometry and GUIDs can be copied.
2. Établir les portées et exclusions partagées avec Ethernet, l'absence de DMA concurrent non maîtrisé, les routes IRQ, la fin de la propriété firmware y compris SMM, l'arrêt des anneaux hérités et l'état de tous les ports. Ne pas réinitialiser globalement. Séparer domaine, interruptions, pages et générations. Exiger drainage, invalidation et retrait prouvés avant réemploi. À défaut, quarantaine. / Establish shared scopes and exclusions, control all DMA and IRQ paths, prove firmware and SMM release, quiesce inherited rings and account for all ports. No global reset. Separate domains, interrupts, pages and generations. Require evidenced drain, invalidation and revocation for reuse. Otherwise quarantine.
3. Contrôler GPT primaire et secondaire, FAT et emplacements exacts, support inchangé et emplacement vierge. Établir le comportement réel des barrières du périphérique avant toute promesse de durabilité. Exiger autorisation MOE distincte, dépôt borné, contrôle de relecture et abandon sans marqueur en cas de doute. / Check both GPT copies, FAT, exact extents, unchanged medium and empty slot. Establish actual device flush semantics before claiming durability. Require separate approval, bounded writes, readback and no marker when report durability is uncertain.

Le [lecteur autonome](novalogs.pyz) est vérifié sur les fichiers du laboratoire. Après une future autorisation et un dépôt effectif, la procédure Mac reste celle du [lecteur](../v025-collecte-groupee/usb.md), en utilisant cette version de l'outil. Le candidat courant ne produit aucun fichier sur la clé. Utiliser la photo QR fixe. / The standalone reader was checked on lab files. After future approval and an actual deposit, use this build of the tool with the linked Mac instructions. This candidate writes no USB file. Use a still QR photograph.
