# Attribution native PCI et VT-d · 3 décembre 2026

**Décision proposée à la MOE.** Retenir cette image pour quatre observations passives, après accord. Attendre les résultats STANDARD et QR des deux PC avant intégration. A8 réseau physique reste fermé. [English](README.en.md) · [Reproduction](reproduire.md) · [Étude et contrat](sources.md)

| | |
|---|---|
| Source | `c2516cc627ba27321fd425f25b2cfc1d3397be32` |
| Base main | `eaa21db2710c5846cdd8d2c4ccbf35aaa9cfff91` |
| x86_64 | `OS-archives/v025-attribution-native/novaos-passif-4005560320-20a5d513.img` |
| USB | 4 005 560 320 octets |
| SHA-256 | `20a5d5132564c5fb89b1859230141a6a6bd5a7b1a75a70a343fa6f27231cfdaa` |
| BOOTX64.EFI | `679a7c56c9a7073a05476a8d61db6809560b8aaf229824f20662412d204b2aeb` |
| NOVAOS.ELF | `b0a38aef1091f2779de2d86fe1d98c38e0d2ce7846e4aa9b778155a3d701d47c` |

Deux constructions indépendantes donnent les mêmes quatre fichiers de démarrage et le même disque, comparé octet par octet. La relecture de la copie archivée confirme le SHA intégral. Conserver ce seul candidat pour identifier les essais jusqu’à remplacement validé. Allocation mesurée de 32 480 blocs de 512 octets sur APFS. Le noyau Ethernet actif du laboratoire est un produit distinct.

## Changement d’attribution

Sur le précédent support, la perte d’une preuve locale invalidait tout le relevé PCI. Le noyau dispose désormais de l’origine des exclusions et vérifie les décodeurs après ExitBootServices. La lecture d’une DRHD exige un titre matériel positif, une portée DMAR compatible et une page libre de concurrence. Les exclusions restent opposables même sans propriétaire utilisable. [Registre physique](../qualifications-demarrage.md) · [Registre des intervalles](../../../boot/preparation-a8/ressources_natives.rs) · [Mappings du noyau](../../../kernel/src/memory/mmio_passif.rs)

| Machine | Obstacle mesuré sur 9a0de66a | Traitement du candidat | Mesure encore indispensable |
|---|---|---|---|
| MSI GE62 6QC | Deux entrées DXE dans des pages de données. 16/16 fonctions, 0/2 DRHD | Si les deux contrôles échouent précisément sur ce type avant appel, conserver les exclusions et laisser PI indisponible. Une table corrompue ou partielle reste bloquante. | Vérifier la population ECAM, les deux VT BAR et les éventuels conflits réels avec les cartes finales. |
| Dynabook TECRA A50-J | Descripteur SPI vide, aucune fenêtre productrice couvrante. 20/21 fonctions, 0/4 DRHD | Borner la cible DMI intégrée du profil documenté, exclure la page SPI et les miroirs BIOS, poursuivre l’inventaire. Aucun accès SPI. | Vérifier les 21 fonctions, la stabilité du BAR et de Command, les éventuelles exclusions GCD et les portées graphique, générale et iTBT. |

La remise privée V2 associe aux intervalles CPU l’espace bus, le segment, le BDF, le registre, la source et le rôle. Les anciens formats restent lisibles. Le noyau découvre les fonctions par ECAM, y compris les identifiants discontinus, puis compare identités, ponts, BAR 32/64, taille ReBAR v1 représentable et fenêtres avec les bornes antérieures. Il examine MSI, MSI-X, ACS, ATS, PRI et PASID. Le parcours générique accepte plusieurs racines disjointes et segments. L’accès réel de ce profil Intel exige une unique fenêtre MCFG prouvée sur le segment zéro. Les tailles ordinaires dépendent encore des descripteurs recueillis avant la sortie EFI. Une population divergente, un traducteur inconnu, un décodeur non borné ou une extension non gérée susceptible de modifier le décodage entraîne un refus.

PCIEXBAR doit corroborer MCFG. Le pont relu, MCHBAR, TOLUD, CAPID0_A et les fenêtres voisines précèdent la comparaison des VT BAR stables avec chaque DRHD. Un alias borné invalide les pages touchées. La carte finale EFI, Limine, les exclusions PCI, ACPI, RMRR et PI disponibles gardent leur veto. Une réservation EFI de type zéro compatible ou un trou ne donne aucun droit à lui seul. Chaque accès passe par la fenêtre temporaire du BSP, RO/NX/UC, contrôle des alias, relecture de la feuille CPU puis retrait. Les adresses DMA héritées restent opaques. Le résultat borne des lectures ponctuelles. Il ne prouve ni exclusivité durable face au firmware ni isolation antérieure.

## Résultats reproductibles

- Darwin ARM64 et x86_64 sous Rosetta, pour chaque cible, ont validé les essais EFI, 16 remises, 15 contrôles MMIO, 5 lectures de registres, 2 présentations et le parcours synthétique complet. Celui-ci exécute la décision du noyau avec des pages en mémoire, les mots observés du pont et une population réduite. **2/2 et 4/4 sont synthétiques**. TOLUD, VT BAR, portées et registres y sont construits. Collision, mauvaise portée et disparition du décodeur empêchent la lecture contestée. Les projections DMAR complètes conservent le refus actif Ambigu/Alias sur MSI et Alias sur Dynabook.
- Q35 passif, sept terminaux conformes, 1/2/4/6/8 vCPU, xAPIC, x2APIC à huit, identifiants discontinus, STANDARD et QR, fragmentation Limine. Le témoin historique reproduit R02. Chaque candidat recense 9/9 fonctions, deux MSI et trois MSI-X. Q35 refuse sa DRHD faute de décodeur Intel indépendant. Zéro pilote actif, zéro pixel divergent, deux assemblages optiques identiques de 13 pages. Les compteurs des trois supports restent stables pendant la fenêtre observée, sans écriture. Les captures Ethernet passives sont vides. La sonde STANDARD vérifie les feuilles et le retrait sur le chemin MMIO observable xHCI. Les permissions d’une vraie DRHD des PC restent à mesurer. [Écran](standard.png) · [Mesures](qualification.json) · [Traces](traces.zip)
- ArmVirt GICv2 atteint les quatre rendez-vous à 1/2/4/8 vCPU. Le contrôle ABI passe avec 48 sélecteurs. Le premier contrôle avait détecté deux liens de lignes périmés dans le registre généré. Les magasins inactifs ont été contrôlés avant et après chaque démarrage, puis leurs copies retirées. Les preuves portent sur les profils émulés.
- Pilotes et services hôtes sur les deux architectures, 13 tests de modèle PCI, 51 tests des services de configuration et 14 tests TCP par architecture, avec les essais SDK et RPC du banc TCP. Quatorze contrôles Python historiques et la relecture du lot Ethernet précédent passent. Le noyau de sonde historique exécute les deux ELF du candidat avec le courtier CPU, six parcours de 288 trames et huit refus. La restitution CPU ne prouve aucun drainage physique. [Résultats Ring 3](acteurs.json)

## Ethernet sous Q35 isolé

Le noyau actif séparé utilise le 82574L émulé, un pair Python par socket locale et le service Ethernet v1. Dans le seul profil de suite, le portail privé du titulaire accepte une trame étendue de 1 560 octets. Les quatre pages DMA gardent leurs directions. Avant réemploi, le courtier vérifie le retour des descripteurs, la progression des têtes et queues et l’état d’interruption. Le parcours réalise **17 allers-retours, 34 trames et deux bouclages de l’anneau** sur une incarnation. La relecture rapproche PCAP, pair, DD, indices, processus, tables et interruptions. Le contrôle rejette chacune des 17 réponses modifiées séparément. [Douze scénarios, captures et journaux](ethernet.zip)

| Fonction | Portée exercée |
|---|---|
| ARP, NDP, IPv6 | Résolutions du voisin autorisé et Echo ICMPv6. Régression ICMPv4 et UDPv4 séparée. |
| Application UDP | Quatrième processus, API Rust native, liaison, destination interdite, échange et fermeture en IPv4 et IPv6. |
| DHCP | Découverte, sélection et validation des attributions v4 et v6. Le premier passage demandait une diffusion IPv4 malgré la réponse unicast. Le passage publié corrige et contrôle ce drapeau. Installation durable, renouvellement et expiration sur ce port restent à qualifier. |
| DNS | A sur IPv4, AAAA sur IPv6, réponse compressée, pair de laboratoire. |
| TCP | Ouverture active, quatre octets, retour et fermeture sur les deux familles par le moteur partagé. Serveur, pertes, concurrence et application SDK TCP sur ce port restent à qualifier. |

Le profil alterne une émission et une réception. Le test observe 40 remappages MSI et huit cadres réemployés après retrait. Les autres scénarios couvrent MSI-X, coexistence de domaines, défaut DMA, IRQ inattendue, disparition du pilote et refus devant SATA, NVMe ou xHCI non remis. La quarantaine est vérifiée sur les défauts concernés. Aucune mesure de performance générale.

## Validation physique et fermeture de v0.25.0

Après autorisation distincte, vérifier l’image et la relecture complète du support dédié. Sur chaque PC, choisir ponctuellement le même USB, d’abord STANDARD puis QR lors du second démarrage. Photographier le tableau final et conserver les pages QR si disponibles. Relever pont, effectif ECAM, SPI ou état DXE, chaque décodeur, chaque refus et les registres lisibles. Arrêter en cas de divergence, activation, écriture ou absence de verdict. Éteindre au verdict local, retirer le support hors tension puis revenir volontairement à Windows. Les accès antérieurs du firmware, son repli et le DMA préalable restent des risques STANDARD.

Comparer les deux entrées par PC. Exiger zéro activation et un résultat explicable par unité. Un refus sûr valide le comportement de refus. Pour fermer l’objectif MMIO, obtenir en particulier la lecture effective de l’unité couvrant le NIC et expliquer toute autre unité refusée. Pour l’activation, lever les ambiguïtés SID/alias et RMRR, démontrer propriété MAC/PHY, stabilité des voisins protégés, domaine directionnel, route IRQ dédiée, drainage, invalidations et révocation. Le producteur matériel de ces preuves ALX/TGP et les essais physiques actifs restent ouverts. Soumettre ces garanties et les limites réseau à la MOE avant clôture de v0.25.0.
