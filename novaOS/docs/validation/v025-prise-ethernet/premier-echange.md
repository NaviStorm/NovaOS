# Première liaison physique proposée à la MOE

**Décision en attente. A8 fermé.** Le candidat passif ne sait pas exécuter cette procédure. Aucun branchement ni envoi demandé. Demander à la MOE de couvrir explicitement la remise contrôlée et la transmission sur un câble isolé. Identifier machine, révision, image, interface, pair, durée et droits de chaque essai. Aucun accès USB natif ni écriture sur support interne.

## Conditions bloquantes avant le câble

1. Sur chaque PC, valider le démarrage passif du nouveau binaire dans les trois modes avant fusion. Consigner le SHA complet, le mode, SMP, les retraits sans incertitude, les verdicts par DRHD, zéro pilote actif et les refus. Conserver les photos ou QR fixes. Comparer aux [six lectures](unites.json). Un changement invalide la preuve concernée.
2. Fournir au courtier une preuve actuelle de [remise de plateforme](droits.md), du propriétaire précédent jusqu'au noyau. Exclure les réarmements firmware, les alias non attribués et les chemins P2P. Conserver ou refuser chaque réservation. Vérifier les consommateurs de toute la DRHD, les BAR, le propriétaire PHY et les sources IOAPIC/MSI. Interdire tout reset global et toute lecture de table héritée sans titre. Faute de remise, arrêter ici.
3. Raccorder le fournisseur matériel et les opérations ALX/TGP au gestionnaire de capacités. Qualifier d’abord son arrêt câble débranché, sans ouverture TX. Prouver sur trace indépendante le blocage des autres SID, la racine sous garde, les pages dédiées avec protections directionnelles, les gardes absentes, les invalidations acquittées et la route IRQ liée au SID avec purge du destinataire. Aucun essai de DMA sauvage sur PC. Maintenir les disques hors délégation, contrôler les commandes et les compteurs d’E/S avec un observateur indépendant. Sans observation suffisante, conserver le refus.
4. Seulement après ces preuves et décision MOE, autoriser une ouverture bornée pour un seul port et un seul pair. Câble point à point sans pont, routage, autre interface ou service automatique. Désactiver les émissions parasites sur le pair dédié. Prévoir une capture Ethernet indépendante dans les deux sens couvrant aussi l’arrêt. Journal en RAM. Aucun secret dans les preuves publiées.

## Mesure proposée

Pour chaque incarnation, consigner un défi public neuf de 16 octets imprévisibles et non nuls dans leur ensemble, les deux MAC unicast et les compteurs initiaux. Autoriser deux trames de 60 octets hors FCS. La première va de NovaOS au pair, la seconde revient après réception exacte. L’en-tête contient destination, source et 88 B5. La charge contient ASCII NV25, le défi, un octet de sens 01 puis 02 selon la trame et les 25 premiers octets de SHA-256 de tout le préfixe, en-tête inclus. Ce contrôle de corrélation ne fournit aucune authentification du pair.

Exiger une complétion TX, une RX livrée au bon titulaire, des octets identiques au fil, la progression de l’IRQ attendue, zéro erreur DMA et zéro écriture protégée. Relever lien, vitesse, duplex, temps émission/retour sur le même compteur, nombre de trames, pertes, erreurs et saturation. Contrôler séparément le refus local du mauvais pair, du mauvais EtherType et de l’ancien jeton. Après fermeture, aucune émission supplémentaire. L’[oracle hors ligne](../../../tests/ethernet_pci/premier_echange.py) lit une capture PCAP classique Ethernet complète, sans FCS ni troncature. Fournir les deux empreintes calculées par l’invité sur ses octets TX et RX indépendamment de la capture. Tous les arguments après le fichier sont hexadécimaux sans séparateurs.

```sh
python3 -B novaOS/tests/ethernet_pci/premier_echange.py "$PCAP" "$MAC_OS" "$MAC_PAIR" "$DEFI" "$SHA_TX" "$SHA_RX"
```

Tout délai dépassé, surprise de trafic, perte de propriété ou incohérence arrête l’essai. Fermer les entrées, masquer les sources, couper les moteurs et BME sous garde, drainer les transactions et écritures postées, retirer routes et contextes, attendre invalidations et purge LAPIC. Relire les registres, rapprocher les prêts, contrôler les voisins et révoquer le jeton. En cas de doute, maintenir cadres, vecteurs et identifiants en quarantaine. Ne pas réessayer automatiquement. Un PCAP conforme seul ne valide ni ce retrait ni le confinement.

# Proposed first physical exchange for MOE review

**Pending decision. A8 closed.** This passive image cannot run the procedure. No cable or transmission requested. Seek explicit MOE authority covering both controlled handoff and isolated traffic. Specify machine, revision, image, interface, peer, time bound and rights. No native USB or internal media writes.

1. Before merging, boot all three passive modes on each PC. Record full hash, mode, SMP, verified withdrawals, each DRHD, zero active drivers and denials. Retain photos or fixed QR and compare with the [six readings](unites.json). Invalidate affected evidence on changes.
2. Establish continuous [platform custody](rights.md). Exclude firmware rearming, unresolved aliases and peer bypass. Preserve or reject each reservation. Check every unit consumer, BAR, PHY owner and IOAPIC/MSI source. No global reset or unauthorised table walk. Stop if custody is missing.
3. Connect the hardware provider and ALX/TGP operations to the capability manager. Qualify shutdown first with cable disconnected and TX closed. Independently witness denial of other SIDs, controlled root, directional private pages, absent guard mappings, completed invalidations and source-bound interrupt routing with destination purge. No stray DMA probes on a PC. Exclude disks and independently observe commands and I/O counters. Insufficient evidence keeps access closed.
4. Only after proof and MOE approval, use one port and peer on an isolated point-to-point cable without bridging, routing, other interfaces, automatic services or background traffic. Capture both directions independently through shutdown. Keep logs in RAM and secrets private.

Record a fresh unpredictable nonzero public 16-byte challenge, both unicast MACs and starting counters per incarnation. Send one 60-byte frame excluding FCS from NovaOS and return one only after exact reception. Use destination, source, EtherType 88 B5, ASCII NV25, challenge, direction byte 01 outbound or 02 inbound, and the first 25 bytes of SHA-256 over the preceding bytes including the header. This correlates frames without authenticating the peer.

Require one TX completion, one RX to its owner, exact wire bytes, expected IRQ progress, zero DMA faults and protected writes. Record link, speed, duplex, round trip using one clock, counts, loss, errors and saturation. Independently test local rejection of wrong peer, EtherType and stale token. No further transmission after close. Run the offline command above on complete classic Ethernet PCAP without FCS, providing independent guest TX/RX hashes and separator-free hex arguments.

Stop on timeout, unexpected traffic, custody loss or inconsistency. Block entry, mask sources, stop engines and BME under custody, drain transactions and posted writes, remove routes and contexts, await invalidation and LAPIC purge. Read back, reconcile loans, verify neighbours and revoke the token. Retain frames, vectors and identifiers on uncertainty. No automatic retry. A matching capture alone proves neither teardown nor isolation.
