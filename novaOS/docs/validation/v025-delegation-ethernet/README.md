# NovaOS v0.25.0 · Délégation PCI et remise de FED91000

[English](README.en.md) · [Qualification](qualification.md) · [Reproduction](reproduire.md) · [Empreintes](SHA256SUMS)

**Décision du 6 décembre 2026. Le Dynabook reste fermé à Ethernet physique.** Aucune interface du démarrage actuel ne prouve qui détient la racine de FED91000 ni qui peut céder BAR0. La nouvelle vérification du producteur peut préciser la provenance de la fenêtre. Même positive, elle ne fournirait aucune de ces deux délégations. Une autre campagne photographique identique ne lèverait donc pas le blocage. Aucun candidat à écrire sur clé. Aucun changement de main, de firmware, du veto GM107 ou des droits physiques. A8 fermé.

Base `05fcadaa11474f43954bbcfbf7c67c2c33f7fd98`. Sources `b88e4675f8a248401091325a826bb256fd554bba`. Les [observations matérielles](../v025-remise-ethernet/physique.md) portent uniquement sur l’image antérieure `2ad2632e`. Aucune nouvelle mesure sur PC.

## BAR0 du I219-V13

Le dernier octet du BAR appartient bien à la fenêtre. La traduction nulle place les 32 pages de [84400000,84420000) à la fin de [6A000000,84420000), en hexadécimal. Le refus historique vient du traitement de l’allocation PI englobante comme une interdiction plate et de la seconde exigence de couverture PI libre. Le fait 1 indique seulement un ImageHandle. Rien ne prouve que cet agent a libéré le contrôleur.

* Avant EBS, le [chargeur](../../../boot/preparation-a8/ressources_mmio.h) recoupe la fenêtre productrice exacte, les deux extrémités GCD, le code de l’image Boot, les services du pont et la route. Le fait 4097 distingue cette provenance du titre chipset. Sa présence sur le Dynabook reste inconnue. Le QR n’accorde aucun droit.
* Le [registre natif](../../../boot/preparation-a8/ressources_natives.rs) rapproche la route, l’identité, le BAR complet et son unique parent. Le [titre consommable](../../../kernel/src/memory/delegation_mac.rs) exige un producteur authentifié par la plateforme, une incarnation et une génération, la clé et les octets de la dernière carte EFI, son pas, une sortie EBS réussie et une exclusion maintenue pendant toute l’observation. Le fournisseur doit garantir le gel même face au SMM, au Runtime et aux interruptions. Le noyau compare ces champs et contrôle la génération jusqu’à la fin. Un tableau rempli par le lecteur ne prouve aucune de ces garanties.
* Le [chemin MAC](../../../kernel/src/memory/mac_passif.rs) contrôle toutes les pages, y compris celles qui ne seront jamais mappées. Seul le descripteur parent exact peut être traversé pour cet enfant. Toute autre collision reste bloquante. Une plage PI libre seule ne suffit plus. Deux passages stables sur les pages +0 et +5000, temporaires RO/NX/UC, limités à huit mots pour TGP. Revalidation ECAM et retrait obligatoire. Un échec consomme le titre présenté à l’ouverture. Aucun droit de remapper la fenêtre entière.
* Le Live appelle ce chemin sans titre, car aucun émetteur OEM vérifié ne permet d’appeler `Gel::recevoir`. Le succès existe dans le banc mémoire. En production, le refus est intentionnel. La comparaison d’identité repose sur l’émetteur de confiance, sans authentification autonome d’un handle par NovaOS.

## Racine et consommateurs

Le [relevé antérieur](../v025-remise-ethernet/preuves-physiques.json) indique GSTS 40000000, RTPS=1, TES=0, racine présente. Le matériel a accepté une racine. La traduction est signalée inactive à l’instant du relevé. Ces bits ne désignent aucun titulaire. Le [courtier](../../../kernel/src/hardware/physical_dma/natif.rs) conserve sa garde froide complète et revérifie GSTS, RTADDR et GSTS juste avant l’écriture, sous son hypothèse d’exclusivité. Aucun suivi de pointeur hérité. Les bancs historiques distincts ne fournissent aucun droit au Live.

Le [protocole coopératif](../../../boot/diagnostic-5u/remise_plateforme.rs) conserve la racine. Il recoupe les consommateurs par unité avec l’inventaire local, les titulaires des alias, leurs domaines, les RMRR et les sources IRQ déclarées. Les contrats, le périmètre étendu, les pages et les routes effectives doivent être authentifiés indépendamment. La simulation reprend les 18 SID, dont le stockage 58:00.0, et les sources IOAPIC 2 et HPET 0. Les domaines, titulaires, empreintes, racine et acquittements sont synthétiques. Les 21 membres du groupe prudent, les dix BME observés, les voisins hors unité et toute gestion autonome restent à couvrir réellement.

1. Le détenteur courant réserve une génération non rejouable en quarantaine avant tout effet. Un refus sans effet doit être certain. Une réponse perdue laisse le gel en place.
2. Sous écrivain unique, arrêter les soumissions, purger les IRQ, invalider les contextes et IOTLB, démontrer la vidange lecture et écriture, traiter les caches des périphériques et d’interruptions, attendre la barrière. Exiger les fins par source ou une preuve d’inapplicabilité. Voir la [spécification Intel VT-d](https://cdrdv2-public.intel.com/831418/vt-directed-io-spec.pdf), notamment les conditions de drainage et d’attente.
3. Comparer époque, carte, propriétaire, racine, périmètre, numéro, étape et liste des fins. Céder sous gel, sans double écrivain. Une interruption ou divergence après réservation maintient la quarantaine, sans libération des pages. Le seul succès est une garde fermée. Aucun remplacement de racine héritée, domaine ouvert, IRQ ou droit de recycler les pages.

Le trait Plateforme exige un détenteur capable d’exécuter et de prouver ces opérations, y compris si le noyau cesse de répondre. Seul le banc en fournit un. Le vérificateur ne peut ni imposer un gel à un firmware inconnu ni fabriquer les acquittements. TES inactif impose aussi de démontrer une protection continue avant toute future reprise des soumissions.

## MAC, PHY et décision suivante

Le [décodage commun](../../../user/ethernet-pci/lecture_bornee.rs) et le [courtier](../../../kernel/src/hardware/physical_dma/port_oem.rs) distinguent lien, gestion concurrente, SWFLAG, masque IRQ, commandes RX/TX et indices de repos. Le bit 6 de FWSM décrit un couplage de reset. Il ne confère aucune propriété PHY. Les indices ne prouvent ni la vidange des anneaux ni la purge des interruptions. Pas de lecture indirecte MDIO, de reset MAC/PHY ou d’accès arbitraire Ring 3. Les essais de retrait et de contention utilisent des registres simulés. BME déjà ouvert et INTx non masqué dans le relevé précédent imposent de vérifier les anciens agents avant toute reprise.

**Condition de reprise.** Obtenir du fournisseur de plateforme un contrat vérifiable pour le démarrage courant, identifiant séparément le producteur du pont, le gestionnaire de l’unité et les agents MAC/PHY. Il doit permettre la délégation, l’arrêt, la préservation des voisins, les invalidations et la révocation sous autorité unique. Sans fournisseur équivalent, la remise sûre sur ce firmware est irréalisable avec les interfaces disponibles. Arrêter cette voie. Ne déduire aucune impossibilité pour tout firmware. Toute activation ultérieure requiert une décision distincte. Fusion conditionnée aux démarrages MSI et Dynabook et à la validation MOE.

## Ce qu’il faut obtenir du fournisseur

| Pièce vérifiable du démarrage courant | Pourquoi le relevé disponible échoue |
|---|---|
| Mandat de l’allocateur pour 00:1f.6, BAR0 seul, lecture UC, sans autre détenteur, invalidé sur nouvelle tentative EBS | Les [services GCD](https://uefi.org/specs/PI/1.8/V2_Services_DXE_Services.html) désignent l’image qui alloue. La [clé de carte EFI](https://uefi.org/specs/UEFI/2.10_A/07_Services_Boot_Services.html) lie la sortie à une carte. Aucune de ces deux données ne fournit le mandat. |
| Autorité nommée pour FED91000, contrôle des autres écrivains, contrats de chaque SID, preuve de continuité et de retrait même en cas de panne | RTPS, TES et l’adresse de racine ne contiennent ni identité authentifiée ni journal des opérations terminées. Aucune lecture de table héritée ne résoudrait cette absence de titre. |
| Protocole d’arrêt de PXE/SNP et de coordination avec la gestion Intel, preuve indépendante du drainage et du silence IRQ | Les bits du MAC restent des observations ponctuelles. SWFLAG ne couvre ni tout le PHY ni la racine partagée. |

Si le propriétaire doit rester résident, lui demander de conserver le contrôle de toute l’unité. Une délégation de domaine sous sa garde nécessiterait une nouvelle qualification et une autorisation. Le présent code s’arrête avant cet octroi. Les interfaces ajoutées sont internes au noyau et au banc. Aucun nouveau contrat public SDK, IPC ou syscall.
