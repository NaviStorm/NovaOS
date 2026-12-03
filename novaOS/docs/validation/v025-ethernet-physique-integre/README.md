# PCI, VT-d et Ethernet — candidat passif du 3 décembre 2026

**Décision soumise à la MOE.** Proposer la même image pour les deux entrées du menu sur le MSI et le Dynabook. Les mesures permettent un diagnostic passif et des échanges Ethernet sur le 82574L émulé. L'admission Ethernet physique reste fermée. [English](README.en.md) · [Dossier d’admission et de retrait](admission.md) · [Reproduction](reproduire.md)

| Élément livré | Valeur |
|---|---|
| Révision source | `98a74041d54488eb62bf0990b78e864ebfe6fc6b`, branche `codex/v025-ethernet-physique-integre` |
| Fichier conservé à côté du dépôt | `OS-archives/v025-ethernet-physique-integre/novaos-ethernet-passif-4005560320-9a0de66a.img` |
| Taille et SHA-256 intégral | 4 005 560 320 octets · `9a0de66a574393e0ab60bd0c5c2f5e04cfb46266cdf7def6026156b4598373fa` |
| Menu | STANDARD par défaut, collecte QR sur sélection. Le même ELF est lié aux deux entrées. |
| Construction | Deux compilations à partir des sources, quatre composants identiques. Deux images GPT/FAT32 reconstruites et comparées octet par octet. NOVAOS et NOVALOGS vérifiées. |

## Quatre observations physiques de référence

La MOA a transcrit les photographies finales du candidat précédent, SHA-256 `7f6044f8459e74228869566c5a9ebcbaced6ee708c18f0a2e0567514971b1114`. STANDARD et QR ont donné **PASSIF OK, zéro pilote actif** sur chacun des deux PC. Les séquences QR complètes et le détail des fenêtres de traduction de la racine restent indisponibles. L'image de cette livraison attend sa propre validation physique. [Registre](../qualifications-demarrage.md)

| Machine | Ressources observées | Cause du refus et nouveau relevé |
|---|---|---|
| MSI GE62 6QC, 8086:1910 rév. 07 | PCI 16/16, 23 exclusions bornées, 17 ressources attribuées. Table DXE `75563cb0`, entrée globale `75567858`, locale `75567764`. Type EFI 04, attributs `0xf`, refus local 21. | Les deux entrées sont dans la même page déclarée Boot Services Data. Les bits de cache de la carte ne prouvent pas que le service y est exécutable. NovaOS refuse d'appeler les entrées. Une méthode indépendante du protocole UEFI Memory Attribute, si elle-même validée en page de code, relève deux fois RP, XP et RO de la page. « Inconnues » couvre notamment protocole absent ou résultat instable. Même une page sans XP ne suffit pas à autoriser l'appel. |
| Dynabook TECRA A50-J, 8086:9a14 rév. 01 | PCI 19/21, 26 exclusions bornées, 17 ressources attribuées. SPI 8086:a0a4 à 00:1f.5, BAR0 `fe010000`, commande `0402`, MSE 1, descripteur EFI `79 00`. | L'End Tag ne fournit aucune ressource mémoire. La commande et le BAR décrivent le décodeur PCI. Il manque la traduction vers une page CPU. La photo indique le nombre de fenêtres de la racine et de couvertures, les bases PCI/CPU et la taille de la fenêtre la plus proche. Deux requêtes GCD peuvent renseigner la géométrie et le titulaire de la page candidate. Aucune lecture du SPI ou de la flash. L'inventaire poursuit les fonctions suivantes après ce refus précis, en conservant le refus global des mappings. |

Sur les deux familles identifiées, le candidat relit également CAPID0_A, EPBAR et DMIBAR par le handle PCI du pont hôte. Il publie le triplet uniquement si les deux lectures concordent. VTDD décrit le fusible. Ces informations restent disponibles avec une carte GCD incomplète. Les nouveaux enregistrements photographiques ne délèguent aucune capacité. Il n'y a pas de premier commit fautif établi pour les comportements de ces firmwares. Le refus GCD et le refus de route appliquent des exigences de sécurité. [Services DXE de PI](https://uefi.org/specs/PI/1.8/V2_Services_DXE_Services.html) · [UEFI Memory Attribute Protocol](https://uefi.org/specs/UEFI/2.10/37_Secure_Technologies.html) · [Intel PCH, 631120-002](https://cdrdv2-public.intel.com/631120/631120-002.pdf)

## Unités concernées

Adresses déclarées par les DMAR historiques des machines. Les photographies communiquées ne donnent aucune mesure de décodeur autorisant la lecture de ces apertures. Le rejeu des projections retrouve 16 et 21 fonctions. Les contrôles stricts d'alias refusent l'admission. [Provenance des données](../../../tests/fixtures/hardware/README.md) · [Références des décodeurs](../vtd-decodeurs-natifs/README.md)

| Machine et unité | Adresse déclarée | Portée et résultat physique |
|---|---|---|
| MSI U1 | FED90000 | iGPU 00:02.0, GFXVTBAR à corroborer. |
| MSI U2 | FED91000 | Unité par défaut, Ethernet 03:00.0 derrière 00:1c.3, SATA et xHCI. VTVC0BAR, domaines et source IRQ non attribués. |
| Dynabook U1 | FED90000 | iGPU 00:02.0, GFXVTBAR à corroborer. |
| Dynabook U2 | FED84000 | Port 00:07.0, iTBT0 non confirmé. |
| Dynabook U3 | FED85000 | Port 00:07.1, iTBT1 non confirmé. |
| Dynabook U4 | FED91000 | Unité par défaut, Ethernet 00:1f.6, NVMe et USB. VTVC0BAR, domaines et source IRQ non attribués. |

## Qualification de cette livraison

| Banc | Résultat et portée |
|---|---|
| Q35 passif | Sept démarrages du candidat, 1/2/4/6/8 vCPU, xAPIC et x2APIC. Identifiants 0,1,2,4,5,6 et 0,2,4,6 vérifiés par QMP. Sept captures 2048 × 2048 conformes, soit 29 360 128 pixels. Deux collectes optiques de 13 pages reconstituent chacune 6 166 octets. |
| Régression mémoire R02 | L'ancienne image reproduit `Occupied / R02` avec la fragmentation injectée. STANDARD et QR du candidat aboutissent avec la même injection sur quatre APIC discontinus. La cause du R02 physique initial reste ouverte. |
| Mappings et supports | Sur STANDARD, lecture indépendante des tables CPU et du PAT, page temporaire RO/NX/UC, puis retrait. Sur les sept parcours, compteurs USB, SATA et NVMe identiques de l'entrée noyau au terminal, témoins SATA/NVMe et SHA du support USB intacts. PCAP des deux cartes sans trames. Les lectures antérieures du firmware sont hors intervalle. [Mesures](qualification.json) · [Traces](traces.zip) |
| ArmVirt/GICv2 | Quatre démarrages, 1/2/4/8 CPU. Masques de rendez-vous 1/3/15/255. Contrôle du GIC, de l'intégrité des originaux et des banques temporaires avant/après. |
| Q35 actif, ELF de laboratoire distinct | Onze profils. IPv4/ICMP et UDP/IPv4 sur le vrai chemin logiciel 82574L émulé, service Ethernet et client Ring 3, avec pair hors invité. Sur UDP, deux trames de 60 octets et un défi de 16 octets comparé dans les deux sens, sommes IPv4 et UDP relues. Trois remappages IRQ, huit lots d’invalidations acquittés, huit cadres réemployés après retrait, FSTS final nul. Le port qualifié traite une paire TX/RX par incarnation. |
| Confinement | MSI-X, deux domaines NIC/bloc et deux incarnations ICMP, faute hors domaine, IRQ inattendue, perte du pilote, refus SATA/NVMe/xHCI. Le disque autorisé continue ses lectures pendant le retrait du NIC. Les compteurs du support interne protégé restent stables. La perte du pilote peut survenir après deux trames et aboutit à la quarantaine. [PCAP, tables, retraits et traces](ethernet.zip) |
| Hôtes Darwin | Sur ARM64 et x86_64 Rosetta, 12 tests des pilotes et 51 tests des services par architecture. Rejeu des deux projections DMAR, tests EFI C (dont allocations GCD nulles, différentes, instables, géométrie et titulaire), remise, photographies et registres. 14 tests des oracles VT-d. Générateur ABI vérifié, 48 sélecteurs. La première invocation manuelle de la suite DHCP/DNS omettait ses options de compilation. La suite officielle a abouti sur les deux hôtes. |

ARP/NDP, IPv6, TCP, DHCP et DNS disposent de qualifications historiques sur VirtIO. Les tests hôtes de cette livraison couvrent leurs services. Le trajet complet de ces protocoles sur le port PCI, les applications de sockets indépendantes sur ce port et les deux PHY physiques restent à qualifier. Les conditions testées sur le 82574L ne s'étendent pas au Killer E2400 ni à l'I219-V13. [Socle réseau](../socle-reseau/README.md) · [TCP](../tcp-natif/README.md) · [Contrats et licences des pilotes](../../ethernet-physique/sources.md)

L'image archivée occupe environ 16,50 Mio alloués sur APFS. Elle est conservée pour vérifier le même support physique et ses deux entrées jusqu'à la validation d'un successeur. La version v0.25.0 reste ouverte.

Le nettoyage a retiré les trois répertoires de compilation et de VM propres au mandat (9 245 520 Kio alloués) et le premier assemblage de vérification écarté. OS-build occupe 0 Kio de fichiers. Le volume de travail indiquait 444 000 000 Kio disponibles au début, puis 435 434 632 Kio (415,26 Gio) après nettoyage. APFS et les autres utilisateurs du volume influent sur ces mesures. Le verrou QEMU est libre. Les 70 branches locales et 43 worktrees incluent les chantiers historiques dont le nettoyage est suspendu. Une seule branche sert à ce lot.
