# Décision MOE · MOE decision

**A8 fermé.** Ce lot livre un diagnostic passif. Aucun envoi, branchement réseau, changement de firmware ou droit physique demandé. La réussite des six démarrages est nécessaire avant toute décision de fusion. L'ouverture active demande une décision distincte **par machine**.

## Une image, six validations passives à consigner par la MOA

Vérifier taille et SHA-256 de l'image du [rapport](README.md). Identifier la clé avant utilisation. Sans câble, conserver les paramètres OEM et identifier explicitement machine, image et mode sur chaque relevé. Aucun démarrage par CodexDev. Aucun export USB natif demandé. Photographies fixes uniquement.

| Machine | STANDARD | QR compressé | QR brut | Seuil attendu d'après le témoin R05 |
|---|---|---|---|---|
| Dynabook | en attente | en attente | en attente | 21/21 PCI, quatre DRHD dont FED91000, aucun pilote |
| MSI | en attente | en attente | en attente | 16/16 PCI, deux DRHD en lecture CPU, veto GM107, aucun pilote |

Pour chaque case relever le verdict terminal passif, SMP complet, absence de R02/R05, les retraits vérifiés et zéro incertain. Le nombre peut évoluer avec les nouvelles lectures. Conserver tous les motifs de refus, le premier obstacle et chaque verdict DRHD. Vérifier les deux reconstructions QR, toutes leurs pages et leurs empreintes propres. Comparer le contenu et expliquer toute divergence entre démarrages, sans présumer leurs octets identiques. Consigner les contrôles omis. Un écart inexpliqué suspend la décision.

Le lecteur conserve les anciens relevés. L'extension privée 17 porte le RID, la version 1 et un refus explicite. L'absence de cette extension ne confère rien. Une attribution CPU ou un verdict passif positif ne vaut jamais un bail. Chercher en priorité GSTS, le motif BAR0 ou ses deux lectures concordantes, la portée PCI/DRHD, les RMRR et sources IRQ déclarées, les voisins opaques et ACS. L'état des tables héritées, les accès du firmware et les alias cachés ne se déduisent pas de ces photos.

## Conditions cumulatives avant une demande d'échange

1. Identifier l'ancien propriétaire et une autorité unique sur toute la durée. Rapprocher au démarrage courant les registres avec les titres, fermer soumissions concurrentes et exclure tout réarmement. Sur Dynabook, obtenir la remise de FED91000 avec continuité des 18 fonctions observées ou refuser. Sur MSI, démontrer une séparation réelle ou la maîtrise du groupe entier incluant le GPU. Voir les [obstacles par machine](droits.md). Aucune réutilisation d'une preuve Q35 ou inter-démarrages.
2. Prouver MAC, PHY, agent de gestion, lien, errata, routes CPU et absence d'alias ou P2P hors contrôle. Préserver toutes les réservations, domaines, interruptions, fonctions de stockage et autres consommateurs. Refuser une liste incomplète. Qualifier le fournisseur de plateforme et le raccordement au courtier de service sous capacité liée au titulaire, au SID et à l'époque. Le candidat n'a aucun fournisseur physique de ces preuves.
3. Avant tout octroi physique, démontrer une traduction fermée par défaut pour tous les demandeurs et alias, aucune fenêtre globale, un domaine privé et les seules pages d'anneaux et de données nécessaires avec sens et taille exacts. Exiger une route IRQ unique remappée avec contrôle de source et destination, aucun repli INTx et aucune route héritée ambiguë. Toute intervention physique d'établissement ou de contrôle actif exige une autorisation préalable séparée et bornée. Si cette preuve est impossible sans enfreindre les protections, s'arrêter.
4. Qualifier avant TX l'arrêt sans câble sous autorisation distincte, la perte du pilote, le refus d'un ancien jeton, les accès hors fenêtre et le comportement sur perte de preuve. Vérifier indépendamment l'arrêt des moteurs et de BME, le drainage des lectures, écritures postées et événements, les invalidations contextes/IOTLB/IEC et caches périphériques applicables, la purge LAPIC, les relectures et tous les prêts. Aucun réemploi avant convergence. Sur doute, bloquer les soumissions et conserver pages, identités, vecteurs et éléments de contrôle en quarantaine. Aucune réinitialisation globale.
5. Fournir à la MOE les preuves, les mesures initiales de protection du stockage, le binaire exact, le port, le pair et la fenêtre autorisée. Attendre son accord explicite. La présente image ne contient aucune option d'ouverture.

## Premier échange proposé après décision uniquement

Câble point à point dédié, aucune passerelle, pont, interface secondaire ou émission automatique. Capture indépendante continue des deux sens jusqu'au retrait. Réutiliser le [format exact NV25](../v025-prise-ethernet/premier-echange.md) et son [oracle](../../../tests/ethernet_pci/premier_echange.py). Un défi public neuf de 16 octets par incarnation, deux MAC unicast autorisées, EtherType 88B5, exactement deux trames de 60 octets hors FCS. La réponse suit la réception exacte de la demande. La corrélation ne garantit aucune authentification.

Exiger un TX achevé et un RX livré au bon titulaire, deux empreintes invitées indépendantes conformes au PCAP, IRQ attendue, zéro autre trame, faute DMA, écriture interne ou altération voisine. Relever vitesse, duplex, compteurs avant/après, latence aller-retour sur une horloge, pertes et état terminal. Fermer, révoquer et vérifier les purges comme ci-dessus. Un écart ou un délai expiré impose l'arrêt, sans reprise automatique. Archiver les refus aussi.

```sh
python3 -B novaOS/tests/ethernet_pci/premier_echange.py "$PCAP" "$MAC_OS" "$MAC_PAIR" "$DEFI" "$SHA_TX" "$SHA_RX"
```

## English · six pending passive results

**A8 remains closed.** No network connection, firmware change, active test or physical grant is requested. Both computers must pass all three modes before a merge decision. Active use needs separate per-machine approval.

Verify size and SHA-256 against the [report](README.en.md). Identify the boot medium. With no cable, retain OEM settings and record machine, mode and image for each run. Operator only. No native USB export. Use still photographs. STANDARD, compressed QR and raw QR are all pending on each machine. Expect 21/21 functions and four DRHDs including FED91000 on Dynabook, 16/16 functions and two CPU-readable DRHDs with the GM107 veto on MSI. Require a passive terminal verdict, full SMP, no R02/R05, zero active drivers and zero uncertain removals. Record the verified count, which can change with the extra reads. Keep every refusal, first obstacle and per-unit verdict. Reconstruct both QR streams completely, verify each digest and explain any differences between boots. Record skipped checks. Suspend the decision on unexplained differences.

Legacy reports remain readable. Private record 17 carries RID, version 1 and explicit denial. Its absence confers nothing. Passive success and CPU attribution grant no lease. Inspect GSTS, the BAR0 refusal or matching samples, declared PCI/DRHD scope, RMRRs and IRQ sources, opaque neighbours and ACS. Photos cannot prove hidden alias exclusion, firmware inactivity or inherited table contents.

### All gates must pass

1. Identify the prior owner and continuous sole authority. Bind live evidence to this boot, stop submissions and exclude rearming. Preserve all 18 observed Dynabook FED91000 functions through handoff. Prove independent MSI separation or custody of the entire group including the GPU. Otherwise refuse. See [ownership](rights.md). Never reuse cross-boot or virtual authority.
2. Prove MAC, PHY, management, link, errata, CPU routing and exclusion of uncontrolled alias or peer paths. Preserve all reservations, domains, interrupt routes, storage functions and other consumers. Refuse incomplete sets. Qualify the platform producer and service broker binding under a holder, RID and epoch capability. This image has no physical producer for these proofs.
3. Before physical grants, prove default-deny translation for every requester and alias, no broad windows, a private domain and only the exact ring and data pages with directional rights. Require one source-checked remapped IRQ route to the intended destination, no INTx fallback or ambiguous inherited route. Physical setup or active inspection itself needs separate prior bounded approval. Stop if proof would require violating protection.
4. Before TX, under separate approval qualify cable-free stop, driver loss, stale token and out-of-range refusals and loss of evidence. Independently confirm engine and BME stop, pending reads, posted writes and event drain, context/IOTLB/IEC and applicable device cache invalidations, LAPIC purge, readback and loan accounting. No reuse until all agree. On uncertainty block entry and quarantine pages, identities, vectors and control resources. No global reset.
5. Submit evidence, baseline storage protection, exact binary, port, peer and time window to MOE. Await explicit approval. This image has no physical enable option.

### First link proposed only after approval

Use a dedicated point-to-point cable without gateway, bridge, secondary interface or unsolicited traffic. Capture both directions independently through teardown. Use the [exact NV25 format](../v025-prise-ethernet/premier-echange.md) and the offline command above with a complete classic Ethernet PCAP without FCS and separator-free hexadecimal values. Require a fresh public 16-byte challenge, two authorized unicast MACs, EtherType 88B5 and exactly two 60-byte frames excluding FCS. Reply only after an exact request. Correlation provides no authentication.

Require one completed TX and one RX to the correct holder, two independently computed guest digests matching the wire and the intended IRQ. No other frame, DMA fault, internal write or neighbour change. Record speed, duplex, initial and final counters, round trip on one clock, loss and terminal state. Close, revoke and prove the purges above. Stop on mismatch or timeout. No automatic retry. Archive failures too.
