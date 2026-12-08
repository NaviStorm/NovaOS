# NovaOS

[NovaNet 07C](components/raccordement/novanet/retrait/README.md) · [English](components/raccordement/novanet/retrait/README.en.md) · [Index des renvois réseau historiques](components/raccordement/novanet/retrait/index.md). Les sources réseau retirées du checkout restent disponibles aux mêmes chemins dans l’assemblage.

Pour construire la révision courante, suivre la [recette hors ligne](components/raccordement/README.md). [NovaDrivers 05C](components/raccordement/novadrivers/retrait/README.md) fournit les pilotes par objets Git vérifiés. Ouvrir les anciens liens relatifs des pilotes depuis l’[index de consultation](components/raccordement/novadrivers/retrait/index.md). Les contrats et clients [NovaSDK](components/raccordement/novasdk/retrait/README.md) sont fournis dans cet assemblage. Le noyau, la bibliothèque VT-d et le module partagé de 5I retrouvent leurs sources dans cet assemblage grâce au [verrou NovaKernel](components/novakernel.lock.json). Voir le [retrait 04C](components/raccordement/novakernel/retrait/README.md) et l’[index des pièces historiques](components/raccordement/novakernel/retrait/historique.md).

NovaOS est un système d’exploitation expérimental à micro-noyau, développé principalement en Rust pour x86_64 et AArch64. Le projet explore une question concrète : comment faire coopérer des programmes, des services et des pilotes tout en donnant à chacun le minimum de droits nécessaire ? Son noyau `no_std` et son interface binaire native (ABI) lui permettent de définir ses propres contrats, sans dépendance obligatoire à POSIX.

**Les deux phases Rust de NovaOS v0.20.0 sont intégrées dans `main`.** Le SDK source `nova-system` 0.2.0 permet de compiler sur l’hôte une application Rust `no_std` pour AArch64 et x86_64. L’exemple admis au catalogue crée deux threads, leur attribue des valeurs TLS distinctes, synchronise leur travail avec un mutex et recueille leurs résultats par jonction. [Guide du SDK](novaOS/docs/sdk-rust-v0.20.0.md) · [Qualification sur les deux architectures](novaOS/docs/rust-sdk-phase2-v0.20.0.md)

Le jalon NovaOS v0.20.0 est clos avec la livraison du SDK Rust natif `nova-system` 0.2.0. [Matrice de clôture](novaOS/docs/cloture-rust-v0.20.0.md)

La v0.19.0 a introduit un pilote NVMe isolé en Ring 3 dans le profil expérimental QEMU Q35 x86_64 avec Intel VT-d. Des capacités distinctes autorisent la lecture, l’écriture et la synchronisation d’un namespace virtuel. Le service NovaFS y monte un volume P9 et confirme ses transactions après la seconde barrière. [Qualification NVMe et limites](novaOS/docs/nvme-phase3-v0.19.0.md) · [Fondations matérielles](novaOS/docs/materiel-phase4-v0.18.0.md)

L’archive UTM AArch64 **v0.17.0** installe un volume NovaFS P9 sur disque VirtIO vierge dans UTM 5.0.8 pour AArch64, puis démarre depuis le disque seul. Le shell série `nsh` exécute des scripts UTF-8 avec variables, conditions, boucles et motifs récursifs depuis le terminal. L’éditeur plein écran `vi` gère des textes de taille dynamique, offre plusieurs niveaux d’annulation et de rétablissement, crée des scripts et enregistre les modifications d’un fichier existant sous un nouveau nom. Il est lancé par le shell, qui délègue les copies, déplacements et retraits aux commandes isolées. **NovaFS v0.9.13** fournit aussi la migration explicite des images historiques sur macOS. [Image installable v0.17.0](distribution/images/novaos-0.17.0-utm-aarch64.tar.gz) · [Procédure UTM](novaOS/docs/fusion-smp-v0.17.0.md#installation-dans-utm) · [Éditeur vi](novaOS/docs/vi-v0.16.2.md) · [Scripts nsh](novaOS/docs/nsh-scripts-v0.16.0.md) · [Commandes natives](novaOS/docs/cli-v0.15.1.md) · [Format et compatibilité](https://github.com/NaviStorm/NovaOS/blob/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS/docs/novafs-p9-timestamps.md)

Le stockage classique et le polling sont actifs par défaut. L’activation des E/S groupées dépend des correctifs expérimentaux de qualification. Les dix profils ont été reconstruits sur les sources v0.18.0. [État de la qualification](novaOS/docs/fusion-materiel-v0.18.0.md) [Journal des versions](CHANGELOG.md) · [Qualification SMP et profil de distribution à un vCPU](novaOS/docs/fusion-smp-v0.17.0.md) · [Mesures du stockage groupé](novaOS/docs/reservations-dma-v0.17.0.md#performance-de-la-sauvegarde-groupée)

La MOA fixe **v0.30.0 comme première version pré-stable autonome, fonctionnelle et exploitable quotidiennement**. Elle exige l’installation native sur matériel physique, un serveur complet et la capacité de compiler NovaOS depuis NovaOS. La première version stable sera décidée ultérieurement au vu des qualifications et de l’usage quotidien. [Périmètre gelé, chemin critique et risques](novaOS/docs/reconciliation-v0300/jalon-prestable.md) [Périmètre approuvé et jalons proposés](novaOS/docs/reconciliation-v0300/proposition.md)

Le catalogue intégral réunit **1 521 083 identifiants** et **4 737 688 observations**. Pour savoir si une application NovaOS peut utiliser une opération, consulter sa ligne dans le registre natif et la qualification indiquée. [Catalogue hors ligne FR/EN](novaOS/docs/api-publiques/reference-locale.md) · [Registre natif et couverture](novaOS/docs/api-publiques/couverture.md)

## Philosophie et architecture

Le portage par recompilation repose sur trois bibliothèques utilisateur optionnelles, NovaCompatPOSIX, NovaCompatDarwin et NovaCompatWin32. Chacune réutilise les API publiques natives et les capacités du demandeur. Le catalogue bilingue distingue les contrats du système, des standards et des bibliothèques tierces. [Architecture et correspondances](novaOS/docs/api-publiques/catalogue/README.md)

NovaOS cible exclusivement les architectures 64 bits x86_64 et AArch64. Sur PC x86_64, le démarrage requiert UEFI. BIOS Legacy et processeurs x86 32 bits sont hors support. La compatibilité dépend des capacités effectivement disponibles, quelle que soit l’année de fabrication. [Politique de plateforme](novaOS/docs/principes-extensibilite.md#plateformes-et-standards-matériels)

NovaOS doit utiliser les ressources découvertes avec un coût proportionné, de la petite machine aux grands systèmes, au moyen d’une image générique par architecture. Cette exigence permanente couvre aussi les services, la distribution et NovaFS. [Principes d’extensibilité et critères de revue](novaOS/docs/principes-extensibilite.md)

Le micro-noyau fournit les espaces mémoire, la préemption et les communications entre processus (IPC). Une capacité désigne un point de communication et les opérations que son détenteur peut y effectuer. Ainsi, une application peut interroger le service NovaFS sans obtenir le droit de programmer le disque. Le pilote en espace utilisateur prépare les requêtes. Un composant de confiance dans le noyau contrôle les descripteurs DMA avant leur publication.

Le noyau commun confie à une couche matérielle propre à chaque architecture les transitions de privilège, les interruptions et la pagination. Les essais sur les deux architectures éprouvent le même contrat utilisateur. Les mesures de latence et de mémoire accompagnent les tests de panne pour guider les choix de performance et de fiabilité.

Le schéma suit le chemin de stockage. Les traits pleins indiquent les échanges actuels et les pointillés les intégrations prévues.

```mermaid
flowchart TD
    app[Shell et commandes natives isolées] --> ipc[IPC à capacités du micro-noyau]
    apps[Applications utilisateur futures] -.-> ipc
    ipc --> fs[Service utilisateur NovaFS]
    fs -->|montage et transactions| moteur[Cœur portable NovaFS]
    moteur -->|adaptateur IPC| bloc[Service utilisateur bloc]
    bloc -->|IPC| pilote[Pilote VirtIO utilisateur]
    pilote --> noyau[Micro-noyau · médiation DMA et HAL]
    noyau --> materiel[Matériel VirtIO émulé par QEMU]
```

## État du projet

**Courtier Ethernet · [six démarrages passifs réussis](novaOS/docs/validation/v025-courtier-passif/physique.md) · [English report](novaOS/docs/validation/v025-courtier-passif/physical.md).** Intégration en attente de décision MOE. [Identité et qualification](novaOS/docs/validation/v025-courtier-passif/README.md) · [English](novaOS/docs/validation/v025-courtier-passif/README.en.md) · [Préparation USB](novaOS/docs/validation/v025-courtier-passif/operateur.md). A8 physique fermé.

**Courtier Ethernet v0.25.0 · A8 fermé.** [Reprise native et retrait sous Q35, conditions sur les deux PC](novaOS/docs/validation/v025-courtier-ethernet/README.md) · [English](novaOS/docs/validation/v025-courtier-ethernet/README.en.md).

**Études Ethernet v0.25.0 · A8 fermé.** [Décision proposée](novaOS/docs/validation/v025-plateforme-ethernet/README.md) · [English](novaOS/docs/validation/v025-plateforme-ethernet/README.en.md). Archives documentaires sans intégration technique · [v025-delegation-ethernet](novaOS/docs/validation/v025-plateforme-ethernet/historique/v025-delegation-ethernet/README.md) · [v025-arbitrage-autorite](novaOS/docs/validation/v025-plateforme-ethernet/historique/v025-arbitrage-autorite/README.md) · [v025-faisabilite-reprise](novaOS/docs/validation/v025-plateforme-ethernet/historique/v025-faisabilite-reprise/README.md)

| Domaine | État | Ce que l’on peut utiliser ou suivre |
|---|---|---|
| Démarrage et affichage | Implémenté | UEFI avec Limine, framebuffer et journal série sur les deux architectures. |
| Diagnostic Live USB x86_64 | Premier essai physique réussi le 28 novembre 2026 | Sur MSI GE62 6QC, le premier EFI STANDARD a terminé l’inventaire depuis la clé Kingston, Secure Boot inactif, avec zéro activation de pilote. La MOA confirme l’arrêt local et le retour à Windows. Le noyau 6A a ensuite atteint le verdict SMP à quatre CPU sur ce MSI. [Registre des qualifications](novaOS/docs/validation/qualifications-demarrage.md) |
| Mémoire et exécution | Implémenté | Mémoire virtuelle protégée, ELF multipages, tas privés, piles gardées, ordonnanceur SMP préemptif qualifié sur 1, 2 et 4 vCPU et processus isolés en Ring 3 ou EL0. |
| Applications Rust | SDK 0.2.0 qualifié sur deux ISA | Compilation croisée, admission au catalogue, piles gardées, TLS et collecte unique après transfert du droit de jonction. |
| ABI et services | Implémenté | Appels système natifs et IPC à capacités entre processus disposant d’espaces d’adressage distincts. |
| Stockage bloc | Implémenté | Lecture, écriture et synchronisation sur un disque VirtIO optionnel. Le service bloc et le pilote s’exécutent en espace utilisateur. Le profil NVMe Q35 se sélectionne explicitement. |
| Transactions NovaFS P9 | T1–T6 intégré, profil QEMU | Lots CoW multifichiers, réservations obligatoires, récupération et sauvegarde durable de référence sur les quatre configurations architecture/secteur. [Preuves T6](https://github.com/NaviStorm/NovaOS/blob/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS/docs/transactions-natives/t6/README.md) |
| Autres fonctions NovaFS | Selon profil | Le moteur macOS gère transactions CoW, snapshots, clones, compression LZ4, chiffrement et vérification des blocs. NovaOS expose le montage et les transactions sur les fichiers des volumes autonomes. |
| Interface texte | Clavier HID et nsh qualifiés sous QEMU | Saisie française et américaine, édition UTF-8 et sessions isolées. Le clavier et le stockage NovaFS coexistent sur ArmVirt et Q35 en 6F/6F.1. [Qualification Q35](novaOS/docs/validation/nsh-novafs-6f1/rapport.md) |
| Environnement utilisateur | Implémenté | Shell série et interpréteur de scripts avec édition UTF-8, historique privé et alias. Commandes isolées, dont `cp`, `mv`, `touch`, `more`, `wc` et `tail`. |
| Réseau | Double pile IPv4/IPv6, sockets UDP et TCP sur VirtIO-net | Sur Q35 et ArmVirt, les applications peuvent joindre un pair par une passerelle, obtenir un bail DHCPv4 ou DHCPv6 et résoudre un nom A ou AAAA. [Configuration statique et routage](novaOS/docs/architecture-ethernet/reseau-configurable.md) · [Commandes DHCP et DNS](novaOS/docs/architecture-ethernet/dhcp-dns.md) · [Captures et mesures](novaOS/docs/validation/dhcp-dns/README.md) |
| Essai Live USB antérieur sur MSI et Dynabook | Gestionnaire et pilote passifs en Ring 3, même image Kingston | Correctif passif de cette révision validé par la MOA sur le MSI (4/4 CPU) et le Dynabook (8/8), même Kingston, zéro activation. Relecture intégrale du support omise par dérogation. A8 réseau actif fermé. [Résultats physiques, nouveau diagnostic et limites VT-d](novaOS/docs/validation/ethernet-confinement-natif/README.md) · [Inventaire matériel Windows et procédure de collecte](novaOS/docs/validation/inventaire-materiel-windows.md) · [Références matérielles permanentes](novaOS/tests/fixtures/hardware/README.md) · [Rejeu VT-d MSI/Dynabook et qualification Q35](novaOS/docs/validation/ethernet-vtd-physique/README.md) · [Relevé physique et candidat à ressources PCI normalisées](novaOS/docs/validation/vtd-normalisation-ressources/README.md) |
| Pilotes Ethernet PCI | Familles ALX et Intel e1000e, port Ethernet v1 | [Image `965e8fcc`, six succès passifs, 53 QR vérifiés](novaOS/docs/validation/v025-courtier-passif/physique.md). Dynabook, fenêtre parente identifiée sans délégation exclusive du BAR0. [Campagne précédente sur `2ad2632e`](novaOS/docs/validation/v025-remise-ethernet/physique.md). [Délégation PCI et remise fermée en laboratoire, propriétaire OEM inconnu](novaOS/docs/validation/v025-delegation-ethernet/README.md). [Reprise par le courtier NovaOS proposée à la MOE](novaOS/docs/validation/v025-arbitrage-autorite/README.md). [Faisabilité non établie sur les deux PC](novaOS/docs/validation/v025-faisabilite-reprise/README.md). Lecture VT-d MSI 2/2 et Dynabook 4/4. Veto GM107 et racine héritée préservés. Aucun nouveau droit DMA/IRQ physique. Ethernet actif et NOVALOGS natif limités aux bancs distincts. [Registre physique](novaOS/docs/validation/qualifications-demarrage.md). Fusion soumise à la MOE, A8 fermé. |
| PCI, MMIO, IRQ et DMA | Profils expérimentaux | Pilote utilisateur EDU sous QEMU et Intel VT-d sur la topologie Q35 qualifiée. |
| Distribution UTM AArch64 v0.17.0 | Qualifiée | Installation GPT et démarrage autonome sur un disque VirtIO avec NovaFS P9. |
| Distribution serveur | Exigée pour v0.30.0 | Mises à jour signées et atomiques, retour de version autorisé et restauration des données protégées. |
| Interface graphique native | Reportée après v0.30.0 | Serveur d’affichage, NovaWM, NovaUI et applications graphiques. Le framebuffer de console reste dans le périmètre serveur. |

## Compiler et démarrer

Préparer d’abord [l’assemblage verrouillé des sept fournisseurs](components/raccordement/README.md). Toutes les recettes ci-dessous partent de la racine de **cet assemblage**. Sur Mac Apple Silicon, utiliser Rust stable avec les cibles `x86_64-unknown-none` et `aarch64-unknown-none-softfloat`, QEMU avec les firmwares EDK II, xorriso et Python 3.12 ou ultérieur.

```sh
make -C novaOS ARCH=x86_64 build
make -C novaOS ARCH=aarch64 build
make -C novaOS ARCH=x86_64 cli
make -C novaOS ARCH=aarch64 cli
```

Les cibles `build` produisent respectivement `novaOS/build/novaos.iso` et `novaOS/build/novaos-aarch64.iso`. La cible `cli` ouvre le shell dans le terminal et conserve son volume de démonstration entre démarrages. La cible `run` sans image ouvre la fenêtre graphique de diagnostic. Depuis `novaOS/`, omettre `-C novaOS`. [Shell, commandes et image de démonstration](novaOS/docs/cli-v0.15.1.md) · [Configuration QEMU et UTM](novaOS/README.md)

## Tester et approfondir

```sh
make -C novaOS ARCH=x86_64 test
make -C novaOS ARCH=aarch64 test
make -C novaOS ARCH=x86_64 file-test
make -C novaOS ARCH=aarch64 file-test
make -C novaOS ARCH=x86_64 cli-test
make -C novaOS ARCH=aarch64 cli-test
make -C novaOS ARCH=aarch64 nsh-scripts-test
make -C novaOS ARCH=x86_64 nsh-scripts-test
make -C novaOS ARCH=aarch64 vi-test
make -C novaOS ARCH=x86_64 vi-test
novaFS/lab/run test --offline
```

Les tests NovaOS exercent en VM le démarrage, les changements de privilège et l’ABI. Les cibles `ipc-test` et `block-test` du même Makefile couvrent respectivement les échanges à capacités et le disque virtuel, y compris les erreurs d’E/S et la relecture après redémarrage. [ABI native](novaOS/docs/abi.md) · [Validation IPC](novaOS/docs/mesures-v0.8.0.md) · [Qualification du stockage](novaOS/docs/stockage-bloc-v0.10.0.md)

NovaFS utilise son propre workspace Cargo et des images jetables. Ses bancs macOS couvrent les coupures simulées, la corruption et la récupération. La validation croisée utilise ARM64 natif et x86_64 sous Rosetta. [Tests de coupure](https://github.com/NaviStorm/NovaOS/blob/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS/docs/novafs-p1-coupures.md) · [Vérification et réparation contrôlée](https://github.com/NaviStorm/NovaOS/blob/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS/docs/novafs-p8-scrub.md) · [Commandes des campagnes et relevés mémoire historiques](novaOS/docs/validation-reorganisation.md)

[Clavier USB et NovaFS simultanés sur Q35, qualification 6F.1](novaOS/docs/validation/nsh-novafs-6f1/rapport.md) · [English](novaOS/docs/validation/nsh-novafs-6f1/report.en.md) · [Console et reproduction](novaOS/docs/validation/nsh-novafs-6f1/reproduction.md)

[Utiliser NovaFS depuis nsh sur ArmVirt et consulter la qualification Q35 de la phase 6F](novaOS/docs/nsh-novafs-6f.md) · [English](novaOS/docs/nsh-novafs-6f.en.md)

## Organisation du dépôt

```text
OS/
├── novaOS/         Micro-noyau, ABI, services, pilotes et bancs QEMU
├── components/     Shell, bibliothèque utilisateur et assemblage des dépendances Foundation
├── distribution/   Image installable UTM AArch64 et documentation
└── README.md
```

Le dépôt [NovaFS](https://github.com/NovaOS-Foundation/NovaFS) fournit le moteur. Seul l’assemblage matérialise les sources sous `novaFS/`. Les liens publics vers l’ancien arbre donnent la copie exacte sous MPL-2.0. Voir le [retrait 02C et les recettes historiques](components/raccordement/novafs/retrait/README.md).

Les images de développement se construisent depuis le workspace assemblé. [NovaOS](novaOS/README.md) · [NovaFS](https://github.com/NaviStorm/NovaOS/blob/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS/README.md) · [Composants](components/README.md) · [Distribution](distribution/README.md)

## Feuille de route

**Cryptographie obligatoire avant v0.30.0 · décision MOA du 4 décembre 2026.** Qualifier l'agilité cryptographique, ML-KEM-768 avec X25519, ML-DSA-65, les signatures hybrides ML-DSA-65 et Ed25519 des exécutables et mises à jour, SSH et TLS 1.3 hybrides, les certificats post-quantiques et le refus des rétrogradations. Intégrer NovaAuth et NovaKeyStore, préserver FIDO2, PIV et YubiKey. Respecter FIPS 203, 204 et 205 selon la primitive. Employer des bibliothèques éprouvées. Vérifier les normes et registres SSH et TLS avant de figer les identifiants. Préparer la migration Secure Boot. Le Secure Boot entièrement post-quantique est reporté après v0.30.0. La refonte attend la validation MOE de l'audit. Ethernet PCIe reste prioritaire pour v0.25.0. [Audit FR](novaOS/docs/reconciliation-v0300/cryptographie/README.md) · [EN](novaOS/docs/reconciliation-v0300/cryptographie/README.en.md)

**Connectivité obligatoire avant v0.30.0.** La qualification Ethernet PCIe native reste prioritaire pour clore v0.25.0. Qualifier aussi Ethernet USB-A et USB-C, Wi-Fi interne PCIe et Intel CNVi avec WPA2/WPA3, partage USB Android et iPhone avec appairage iPhone sécurisé. Mutualiser le gestionnaire USB natif et xHCI, la découverte dynamique et la sélection automatique de pilotes par famille en Ring 3 avec confinement DMA/IRQ. Utiliser une pile commune IPv4/IPv6, DHCP, DNS, TCP, UDP et pare-feu. Gérer plusieurs interfaces simultanées, leur sélection automatique ou manuelle et le basculement. Documenter dépendances, protocoles et licences des firmwares par variante. Toute activation physique reste soumise à une autorisation distincte. [Dépendances et preuves](novaOS/docs/reconciliation-v0300/connectivite.md) · [English](novaOS/docs/reconciliation-v0300/connectivite.en.md)

**Socle réseau v0.25.0.** La configuration des interfaces, le routage et les ports éphémères (`2fa57e61`), puis DHCP et DNS (`48f4367c`), ont rejoint `main` après IPv4/IPv6, ARP/NDP, ICMP, UDP et TCP. Leur qualification en laboratoire sert de base aux pilotes physiques. [Résultats réseau](novaOS/docs/validation/dhcp-dns/README.md) · [Priorités historiques après T6](novaOS/docs/reconciliation-v0300/priorites-apres-t6.md) · [Critères à atteindre](novaOS/docs/reconciliation-v0300/connectivite.md)

La lignée transactionnelle T1–T6 est intégrée à `main` dans son profil expérimental. Sur Q35 et ArmVirt, en secteurs de 512 et 4 096 octets, la suppression après saturation puis la création ont abouti. La sauvegarde de référence de 4 Mio a été confirmée en 404,688 à 456,000 ms côté hôte, avec 64 allers-retours, dons acquittés compris, puis relue après redémarrage. [Résultats et limites de T6](https://github.com/NaviStorm/NovaOS/blob/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS/docs/transactions-natives/t6/README.md)

Avant v0.30.0, qualifier le POSIX requis pour le serveur et les outils de développement. Après v0.30.0, étendre progressivement les compatibilités Linux, macOS et Windows. L’inventaire à long terme vise toutes les API publiques documentées de Linux, POSIX, macOS et Windows et leurs principaux frameworks et standards, du système au multimédia, à l’IA et au calcul parallèle. Déployer les adaptateurs Darwin et Win32 selon leurs dépendances, dont NovaGPU, NovaWM et NovaUI. Chaque livraison annonce ses fonctions effectivement qualifiées. [Jalons détaillés](novaOS/docs/reconciliation-v0300/proposition.md) · [Domaines du catalogue](novaOS/docs/api-publiques/catalogue/domaines.csv)

Le profil serveur v0.30.0 exige les SDK natifs Rust, C et C++, les contrats de services versionnés, la documentation FR/EN et la conservation des exécutables stables sur chaque architecture. NovaKeyStore, distinct de NovaAuth, est obligatoire pour la garde des clés et secrets. Les lots réseau approuvés du 27 novembre, jusqu’à v0.29.x, restent exigibles. NovaGPU, NovaWM et NovaUI appliquent les mêmes règles à leur livraison. [Audit et matrice](novaOS/docs/api-publiques/README.md) · [Contrat NovaKeyStore](novaOS/docs/novakeystore/contrat.fr.md) · [Jalons réseau validés](novaOS/docs/reconciliation-v0300/proposition.md#jalons-réseau-validés)

La feuille de route privilégie les standards matériels modernes. Elle prévoit la conservation d’un mécanisme ancien uniquement si un matériel moderne admissible en a encore besoin. La prise en charge des périphériques obsolètes reste facultative. [Critères de plateforme](novaOS/docs/reconciliation-v0300/contrat-plateforme.md)

Chaque jalon audite les bornes du composant concerné, les petits profils et son comportement au dépassement. La revue couvre également la RAM et les largeurs d’adresse futures, les bus, périphériques, volumes, fichiers, connexions et capacités NovaFS. [Programme d’audit progressif](novaOS/docs/principes-extensibilite.md#programme-daudit-progressif)

**Décision MOA du 28 novembre 2026.** Avant la pré-stable v0.30.0, NovaOS devra qualifier au moins 1 024 CPU logiques et exploiter les classes de cœurs x86_64 et AArch64 sur une image générique par architecture. Les politiques performance, équilibre et économie devront respecter l’affinité et les capacités de chaque tâche. Les seuils de 128 et 256 CPU deviennent des jalons intermédiaires. Les extensions à 2 048, 4 096 et 8 192 CPU ou davantage sont prévues. [Architecture CPU et preuves requises](novaOS/docs/reconciliation-v0300/cpu-prestable.md)

NovaOS vise une image générique par architecture et une autorité de signature indépendante. Le propriétaire choisit le mode Secure Boot. Les contrôles des paquets restent obligatoires dans les deux modes. Le diagnostic STANDARD peut inventorier un PC avec une protection DMA antérieure indéterminée. Le profil RENFORCÉ exige la preuve de cette protection dès avant chargement. A8 est clôturé pour l’essai MSI du 28 novembre 2026. L’attribution VT-d y est restée ambiguë. L’isolation DMA et l’absence d’E/S internes sur cette machine ne sont pas démontrées. [Relevé physique 5Y](novaOS/docs/diagnostic-uefi-5y.md) · [Décision 5H](novaOS/docs/reconciliation-v0300/decisions.md#decision-5h) · [Profils et qualification 5W](novaOS/docs/diagnostic-uefi-5w.md)

Sous QEMU Q35 x86_64, le Live USB générique 5Z démarre le noyau, initialise sa mémoire et exécute son ordonnanceur avec 1, 2 ou 4 vCPU. Les essais physiques ultérieurs sont consignés dans le registre cité ci-dessous. [Qualification 5Z et image](novaOS/docs/diagnostic-uefi-5z.md)

Le 28 novembre 2026, la MOA a démarré le même noyau générique 6A sur le MSI GE62 6QC et sur un Dynabook de modèle non précisé. Le MSI a atteint le verdict OK à quatre CPU. Sur le Dynabook, le dernier jalon visible était « Ordonnanceur actif ». La MOA a confirmé le retour à Windows sur les deux machines après extinction manuelle. A8 reste fermé pour tout nouvel essai. [Registre physique](novaOS/docs/validation/qualifications-demarrage.md) · [Qualification du candidat 6B](novaOS/docs/live-noyau-6b.md)

Le 28 novembre 2026, la MOA a confirmé sur le Dynabook le verdict OK du noyau 6B.1, avec huit CPU démarrés et ordonnancés, le calibrage TSC par CPUID 0x15 et le retour à Windows. Le SHA-256 de la clé a été vérifié après écriture. Sur le MSI GE62 6QC, la MOA a également confirmé le verdict OK à quatre CPU, le calibrage A00 sur PIT0 et le redémarrage de Windows. L’identité de la clé de cet essai MSI reste à confirmer. [Registre physique](novaOS/docs/validation/qualifications-demarrage.md)

Sous QEMU Q35, le noyau x86_64 peut persister son journal avant l’ordonnanceur puis au verdict, sur la partition FAT32 NOVALOGS du support USB amorcé. Ce profil exige une remise xHCI authentifiée après `ExitBootServices` et une isolation VT-d contrôlée. Le chemin physique conserve la RAM et l’écran. [Qualification 6C](novaOS/docs/live-noyau-6c.md)

Lors de l’essai antérieur du Dynabook, le noyau 6B a affiché R05 au calibrage APIC, avec huit CPU découverts et seul le BSP entré dans l’ordonnanceur. Le SHA-256 source a été vérifié, la relecture intégrale de la clé reste à confirmer. [Relevé physique](novaOS/docs/validation/qualifications-demarrage.md)

Le serveur devra prendre en charge les usages déclarés de bout en bout sur **QEMU x86_64**, référence principale, et **QEMU AArch64**, seconde référence obligatoire. Les critères couvrent l’installation autonome, les comptes et ACL, les données surprotégées, les threads utilisateur, la CLI/TUI, le réseau double pile et son pare-feu, les services, le serveur SSH, le client SSH, les transferts SFTP et la reprise après incident. L’équivalence avec un serveur Linux s’évalue sur ces usages. Le Tecra A50-J reste une cible physique expérimentale. [Décisions MOA](novaOS/docs/reconciliation-v0300/decisions.md) · [Parcours serveur bloquants](novaOS/docs/reconciliation-v0300/acceptation-serveur.md)

**Exigences réseau approuvées le 27 novembre 2026.** La pré-stable v0.30.0 exige aussi les services de fichiers NFSv4.1/v4.2 et SMB 3.1.1 en client et serveur, le Web jusqu’à HTTP/3, l’identité d’entreprise, les VPN, le stockage bloc distant, la messagerie et l’exploitation réseau. Les services serveur seront désactivés par défaut. La MOA a validé la répartition des jalons réseau v0.26.0 à v0.29.x. [Rôles et critères par protocole](novaOS/docs/reconciliation-v0300/acceptation-serveur.md#matrice-réseau) · [Tableau des jalons réseau](novaOS/docs/reconciliation-v0300/proposition.md#jalons-réseau-validés)

La distribution vise une base système immuable et des données utilisateur modifiables. Les garanties de mise à jour signée, de rollback et de restauration avec les droits en vigueur restent à réaliser. Les catalogues de pools et volumes chiffrés natifs restent ouverts. Pour v0.30.0, les compilateurs Rust, C et C++, l’éditeur de liens, les bibliothèques et les outils de construction, dont Cargo, devront s’exécuter sur NovaOS. Depuis `nsh`, chaque programme de référence devra être compilé, lié puis exécuté sur place. NovaWM et NovaUI sont conservés pour l’après-stable, sans numéro attribué. [Plan de livraison proposé](novaOS/docs/reconciliation-v0300/proposition.md)

La qualification du service natif de sauvegarde et de restauration doit précéder la livraison des compilateurs Rust, C et C++. La récupération du registre NovaAuth fait d’abord l’objet d’une proposition 2-sur-2 pour QEMU, soumise à arbitrage. [Contrat de récupération et critères de passage à la production](novaOS/docs/novaauth-recuperation-2-sur-2-v0.24.0.md)

## Contribuer

Pour signaler un problème, indiquer le commit, l’architecture, la commande de reproduction et le résultat observé. Pour proposer une amélioration, décrire le besoin et le composant concerné. Une contribution au code gagne à inclure un test qui exerce le comportement modifié, les résultats sur les cibles concernées et la mise à jour du contrat documenté.

## Licences

NovaOS, le shell, les commandes CLI et leur bibliothèque sont distribués sous licence MIT. NovaFS est distribué sous Mozilla Public License 2.0. Les avis des dépendances embarquées accompagnent les images NovaOS dans `licenses/`. Chaque autre composant relève de sa licence propre lorsqu’elle est définie. [Licence NovaOS](novaOS/LICENSE) · [Licence des composants CLI](components/LICENSE) · [Licence NovaFS](https://github.com/NaviStorm/NovaOS/blob/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS/LICENSE)
