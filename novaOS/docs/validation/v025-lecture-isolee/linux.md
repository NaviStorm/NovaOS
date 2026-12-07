# Skylake et VT-d sous Linux

[Résultats](README.md) · [English](linux.en.md) · [Fichiers vérifiés, empreintes et lignes](sources.md)

Le MSI peut utiliser Ethernet sous Linux sans que le système sache interpréter le bloc propriétaire de son GPU. Trois questions ont des preuves différentes. Où le CPU adresse-t-il sa lecture des registres de remappage ? À quelle unité parvient une requête d'un périphérique ? Quels périphériques peuvent contourner cette traduction ou présenter la même identité ? La première question relève du décodage descendant. Les deux suivantes conditionnent le prêt de pages et d'interruptions.

Reconstitution du chemin x86 natif de Linux 7.4-rc2 à partir des sources locales et de la [projection matérielle](../v025-confinement/physique.json). Sans trace Linux de ce démarrage, on ignore les options du noyau, les groupes réellement créés, les écritures ACS réussies et même si la traduction a servi à ALX. Les numéros de lignes sont ceux de la [révision étudiée](sources.md). Une politique désactivée, un échec, Xen ou un démarrage de secours peuvent changer le chemin.

## Séquence et conditions

```text
start_kernel
  setup_arch → mm_core_init → detect_intel_iommu → CAP / ECAP
  init_IRQ → timer / APIC → enable_IR_x2apic
                           ↳ IR ? dmar_table_init → IRTA → IRE
  PCI (subsys_initcall)
  pci_iommu_init (rootfs_initcall)
    → intel_iommu_init → dmar_table_init → dmar_dev_scope_init
    → init_dmars → iommu_device_register → domaines → TE
  ALX → probe → open
```

1. **Détection précoce.** `mm_core_init` et `arch_mm_preinit` aboutissent à `pci_iommu_alloc` puis `detect_intel_iommu` (mm_init, init_64, pci-dma et intel/dmar 568–680, 881–1022). Recherche ACPI DMAR, contrôle des longueurs et des DRHD. Pour chaque base déclarée non nulle, mapping précoce temporaire et lecture CAP/ECAP. Une paire entièrement à un est suspecte et refusée. Le mapping est retiré. Après détection valide, Linux installe le crochet x86. Le drapeau de refus du firmware dans DMAR peut interdire la traduction. La demande ACS est conditionnelle. La décision de traduction dépend aussi de la politique de démarrage, de tboot et de l'opt-in de plateforme.
2. **Catalogue commun.** Au premier consommateur (souvent les interruptions), `dmar_table_init` mémorise son résultat. Le parseur distingue DRHD, RMRR, ATSR et structures associées. `dmar_parse_one_drhd` conserve segment, base, taille encodée et portées. Il traite les doublons et place les unités générales après les spécifiques. `alloc_iommu` et `map_iommu` réclament la plage de registres dans l'arbre de ressources, la mappent, lisent les capacités, étendent si nécessaire pour les invalidations et défauts, contrôlent la largeur et relèvent version et état par unité (intel/dmar 408–455, 1039–1212). Cette réservation arbitre les usages connus du système. La base vient du firmware. Linux n'attend ni le décodage du VSEC ni une seconde preuve par MCHBAR.
3. **Interruptions, voie conditionnelle précoce.** L'initialisation APIC et des minuteries x86 rejoint `enable_IR_x2apic`, puis la préparation et l'activation du remappage (apic, irq_remapping commun 100–149 et Intel 458–603, 700–868). Vérifier politique, errata, drapeau DMAR, portées IOAPIC/HPET, capacité IR, opt-out x2APIC et EIM. Selon le résultat, repli ou refus. Construire tables IR et domaines IRQ, traiter l'état hérité, mettre en place l'invalidation en file, installer IRTA, invalider et activer IR. Les entrées contrôlent source ou bus suivant type, alias et politique (275–412, 1358–1408). IR peut précéder la traduction DMA. Un bit actif ne démontre ni l'autre ni l'origine de ses tables.
4. **PCI puis résolution des portées.** Le cœur PCI énumère, peut dimensionner ou déplacer des BAR et prépare ACS. Au `rootfs_initcall` de pci-dma, `intel_iommu_init` réutilise ou construit le catalogue, résout les chemins PCI/ACPI et suit les changements de bus (`dmar_dev_scope_init`). `device_lookup_iommu` considère le demandeur DMA réel, la PF pour la portée d'une VF, une fonction ou un pont ancêtre couvert puis l'unité générale du même segment. Conserver le RID effectif à programmer. Des unités spécifiques vides ou graphiques peuvent être ignorées selon la politique (intel/iommu 459–522, 1879, 2692–2822, intel/dmar 215, 681, 804).
5. **Traduction.** Si la politique le permet, `init_dmars` prépare les invalidations (file ou registres selon capacités), limite les fonctions communes et traite la traduction héritée. Un démarrage ordinaire peut la couper. Le noyau de secours kdump peut copier des contextes, avec abandon de la reprise si nécessaire. Allocation des racines, vidage des écritures, installation et invalidations, file de demandes de pages si applicable, traitement des défauts. Enregistrement de chaque IOMMU, détection et groupement des clients, domaines par défaut et régions réservées, puis activation de la traduction nécessaire et retrait des protections PMR selon la voie prise (intel/iommu 691, 953, 1749–1875, 2692–2822). L'attachement peut être différé. Une erreur peut désactiver le remappage ou arrêter le démarrage si imposé. Ces écritures ne sont pas permises par le diagnostic NovaOS.
6. **Pilotes.** Les contextes traduisent les RID et leurs alias. Un pilote réseau PCI peut ensuite réclamer ses ressources, autoriser le maître de bus et, à l'ouverture, préparer anneaux et interruptions (`alx_probe`, `alx_open`, `__alx_open`). Aucune dépendance fonctionnelle à Nouveau dans cette chaîne. [Étude GM107, Nouveau et BSD](../v025-confinement/isolation.md).

## Projection exacte du MSI

La [DMAR OEM privée inventoriée](../v025-geometrie-ecam/sources.md) porte l'empreinte `9fe721e1eee06627f2d7aa39f14c756736d6c7d8f76399f017f26509e49664f2`. Les adresses suivantes sont des observations. Les deux bases sont découvertes à l'exécution. Le [fichier public de test](../../../tests/fixtures/hardware/README.md) emploie des adresses synthétiques.

| Base | Sélection par portée | Vérification supplémentaire de NovaOS |
|---|---|---|
| FED90000 | Segment 0, fonction intégrée 00:02.0 explicite, distincte du GPU discret | GFXVTBAR, MCHBAR +5400 hex |
| FED91000 | Reste du segment 0, dont ALX 03:00.0, xHCI 00:14.0, SATA et NVIDIA 01:00.0, 15 fonctions dans le relevé | VTVC0BAR, MCHBAR +5410 hex |

Les réserves RMRR gardent leurs portées propres. Linux construit les réservations directes nécessaires. Lire un DRHD ne suit aucune racine DMA et ne délègue aucune de ces plages.

## ACS, alias et machines sans pilote

- La détection des capacités et leur activation sont distinctes. `pci_acs_init`, `pci_enable_acs` et le chemin de configuration DMA du bus peuvent préparer le matériel avant le calcul du groupe, y compris avant le pilote fonctionnel. Vérifier aussi restauration et paramètres de politique (pci.c 897, 1028, 1905, 3747, pci-driver.c 1732, cœur IOMMU 469). Le fichier acs.c est absent.
- Sur **A110/A113**, ports PCH 00:1c.0 et .3, le correctif Sunrise Point de quirks.c (5074–5154, 5317, 5550–5577, 5613 et suivantes) lit deux DWORD. Pour une capacité à +140 hex, CAP est à +144 et **CTL à +148**. Le zéro de la demi-partie haute à +146 est sans valeur probante. Le dernier relevé établit CAP=000F. Il manque le vrai CTL. Ce correctif ne décrit pas le PEG 1901.
- Si le vrai CTL vaut effectivement zéro, aucune redirection annoncée n'est activée. Pour le groupement Linux, SV, RR, CR et UF demandés (001D) sont filtrés par les capacités annoncées avec traitement particulier d'EC, soit 000D exigés dans cet exemple. Le zéro échoue. Si l'activation est demandée, le correctif peut programmer les bits pris en charge, dont le blocage de traduction suivant ATS et la confiance donnée au port. Depuis zéro, 000D ou 000F sont possibles si l'écriture tient. Vérifier le registre effectif. Des options peuvent encore changer la politique. NovaOS n'écrit rien, n'accorde ici aucune coupure de groupe et maintient ses propres exigences, dont UF. Ne pas transférer un résultat du PCH au PEG.
- `pci_device_group` remonte jusqu'à une séparation ACS suffisante, examine les alias et les fonctions voisines non séparables. `pci_for_each_dma_alias` inclut les identités réelles, masques de particularités et changements d'identité aux ponts. Une redirection P2P locale peut éviter la DRHD. Sans séparation, traiter ensemble les demandeurs liés, y compris les dépendances transitives. Une DRHD peut néanmoins servir plusieurs groupes. Une absence d'ACS sur un lien ne décrit pas à elle seule tout le système (iommu.c commun 1491–1680, search.c 28, quirks.c 4440).
- Le groupe porte un domaine par défaut selon les pilotes, les politiques et les capacités. Traduction stricte ou invalidations différées, identité et exceptions de réservation n'offrent pas les mêmes garanties. Les périphériques marqués non fiables imposent des contraintes supplémentaires. L'exclusivité d'un groupe prêté à VFIO a son propre protocole. Un périphérique sans pilote graphique peut déjà appartenir à un groupe. L'absence de pilote ne certifie ni domaine bloquant, ni maître arrêté, ni arrêt des interruptions, ni drainage. Le domaine bloquant explicite Intel retire des traductions et traite les caches selon le mode, distinct de cette simple absence (cœur 282, 627, 1879, 1955, 3148, 3423, Intel 1154, 2861, 3262, 3368, 3524, 3578, 3625).

Linux accepte donc des hypothèses de firmware et peut prendre la main sur des ressources que le profil passif doit préserver. Le [correctif NovaOS](preuve.md) porte uniquement sur ce que le CPU peut lire sans atteindre la feuille opaque. Il laisse entière la démonstration préalable à toute émission.
