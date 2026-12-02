# Candidat de diagnostic passif des décodeurs VT-d

**Décision proposée à la MOE.** Autoriser séparément, si souhaité, un démarrage de collecte photographique sur chacun des deux PC. Le candidat x86_64 a atteint son verdict sous Q35. L’attribution des deux DRHD du MSI et des quatre du Dynabook reste à mesurer. A8 réseau physique reste fermé. [English](README.en.md) · [Procédure opérateur](operateur.md) · [Reproduction](reproduire.md)

| Livrable | Valeur |
|---|---|
| Image archivée | Répertoire frère du dépôt, `OS-archives/vtd-collecte-decodeurs-physiques/novaos-vtd-passif-4005560320.img` |
| Taille logique | 4 005 560 320 octets. GPT principale et secondaire, ESP FAT32 NOVAOS, FAT32 NOVALOGS vierge au format v2 |
| SHA-256 intégral | `f34db95b5f12cfc2575754a67d04a03c6bdf2c0786aec31b0d91667cd78a4025` |
| Base intégrée | `f3669d42280613e19b313b598a8e494b43b144fc` |

### Lecture de la photographie

L’écran final réunit l’identité et la révision du pont hôte, les bases PCIEXBAR/MCHBAR rapportées par EFI, CAPID0_A et VTDD, les VT BAR et fenêtres voisines applicables, le bilan EFI/PI et les exclusions. Chaque DRHD renvoie au registre nommé dans le tableau de valeurs brutes. « actif » décrit son bit d’activation. « stable » signifie que les deux échantillons sont identiques. « accord oui » exige une base activée, valide et identique à la base DMAR. Seul « ATTRIBUE » signifie que l’ensemble des exclusions et le lecteur passif ont abouti. « non lu », « non confirme » et « INSTABLE » distinguent trois situations différentes. Un refus ne se transforme jamais en valeur zéro. Le message « VERDICT PASSIF OK » signifie que le diagnostic est arrivé à son arrêt local, y compris si toutes les DRHD ont été refusées. [Capture Q35 standard](standard.png)

Les échantillons proviennent du mappeur existant. Les identifiants, portées, fusible, MCHBAR, fenêtres voisines, ressources EFI/GCD, inventaire PCI, exclusions RMRR/HPET/APIC/RAM et alias CPU conservent leurs contrôles. Les valeurs sont copiées au moment des lectures autorisées et gardées en RAM même si la validation échoue ensuite. Le noyau ne lit pas un registre hors profil pour compléter une case vide. En cas d’admission, il lit VER, CAP, ECAP, GSTS, FSTS et RTADDR, ainsi que IQA et IRTA si annoncés par ECAP. Les adresses de tables restent privées. La photo indique leur présence et le mode de racine. Aucune table DMA héritée n’est parcourue. Les deux prélèvements restent des observations ponctuelles. [Catalogue des registres, sources Intel et conditions d’admission](../vtd-decodeurs-natifs/README.md)

### Qualification du candidat exact

| Essai | Résultat observé |
|---|---|
| Q35, démarrage par défaut, quatre vCPU xAPIC | 4/4 en ligne, zéro pilote actif, arrêt local. Aucun QR. Pont 8086:29c0 révision 00, PCIEXBAR EFI e0000001, MCHBAR nul. Refus explicite faute de décodeur VT-d indépendant. |
| Q35, choix 2 au menu, deux vCPU xAPIC | 2/2 en ligne, 13 QR affichés, décodés depuis les captures par Vision, reconstitués en 6 166 octets vérifiés par SHA-256. Retour à la synthèse photographiable. [Capture après QR](qr.png) |
| Console | Résolution GOP sélectionnée automatiquement, 2048 × 2048 sur les deux essais. Police 8 × 8. Zéro pixel divergent sur 4 194 304 pixels par image finale. Le lecteur indépendant recompose le texte depuis le journal série et la police de référence. |
| Confinement | Zéro écriture USB, SATA ou NVMe durant les deux démarrages. Compteurs bloc identiques de nova_start au verdict. Aucune transaction enregistrée dans cet intervalle parmi les écritures PCI/VT-d, lectures VT-d, commandes xHCI, SATA et événements Ethernet surveillés. Les deux PCAP sont vides de trames. Les trois supports conservent leurs empreintes. Le firmware a lu 4 608 octets SATA avant l’entrée noyau à chaque démarrage. |
| OVMF | Profil inactif. Une copie jetable pour la campagne finale, contrôlée avant et après chacun des deux départs. Les quatre bases de confiance et les originaux ont été vérifiés. Copie retirée. |
| Fixtures, Darwin ARM64 et x86_64 sous Rosetta | Sur chaque architecture, deux tests de présentation (deux ou sept moteurs, actif, désactivé, instable, partiel, admission et refus), 14 tests MMIO et cinq tests de registres réussis. ABI vérifiée à 48 sélecteurs. Aucun chipset physique mesuré ici. |
| Reproductibilité | Deux arbres de construction séparés à partir de Limine 10.8.5, rustup stable, mêmes sources et paquets. PE, ELF, configuration et notices identiques. La comparaison intégrale de l’image archivée avec l’image virtuelle démarrée a réussi. |

Le format NOVALOGS, le gestionnaire de privilèges et les pilotes Ethernet restent ceux du socle accepté. La campagne concerne le profil Secure Boot inactif. Les lectures préalables du firmware, le comportement SMM, l’isolation DMA physique et le retour Windows sortent des mesures Q35. La validation historique du mappeur RO/NX/UC positif est distincte du refus observé dans le diagnostic standard. [Empreintes et mesures](qualification.json) · [Traces brutes et pages QR émulées](traces.zip) · [Preuve indépendante du mapping positif](../vtd-decodeurs-natifs/README.md)
