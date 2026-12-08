# Consignes NovaOS

Pour [NovaAuth 08B](../components/raccordement/novaauth/README.md), conserver les copies historiques et les témoins réservés. Utiliser l’assemblage, le contrôle avant outil et des sorties extérieures à `user/novaauth`.

Pour le noyau, le constructeur mixte, 5U et le fichier partagé de 5I, consulter le [retrait NovaKernel](../components/raccordement/novakernel/retrait/README.md). Les chemins relatifs ci-dessous désignent l’assemblage. Les propriétaires des contrats et les huit verrous restent distincts. Pour les pilotes, utiliser l’[assemblage NovaDrivers](../components/raccordement/novadrivers/retrait/README.md). Conserver les trois comptes rendus de qualification et consulter les anciennes pièces depuis leur [index](../components/raccordement/novadrivers/retrait/index.md).

Pour le SDK, les contrats ABI, les générateurs et les tests, utiliser l’[assemblage vérifié](../components/raccordement/README.md) et le contrôle du registre avec index temporaire. Rejouer les anciennes recettes à la révision de leur preuve.

Appliquer la [méthode commune de développement, d’intégration et de stockage](../AGENTS.md#développement-intégration-et-stockage). Travailler sur la branche du chantier dans le dépôt principal, réserver les worktrees au parallélisme et aux suspensions, dimensionner les essais au changement et réutiliser les caches compatibles. À la clôture, vérifier les preuves restaurables et nettoyer les sorties devenues inutiles.

Appliquer la [politique des images de campagne](../AGENTS.md#images-de-campagne) aux disques UTM et QEMU. Avant de supprimer les copies de travail après chaque campagne, contrôler les lecteurs des VM utilisées, les disques de base QCOW2 et leurs dépendants. Identifier individuellement les images de livraison et les supports indispensables à une reprise. Archiver les preuves minimales de chaque qualification reproductible et justifier individuellement toute image conservée.

Appliquer le [contrat transversal](docs/api-publiques/contrat.fr.md) aux protocoles, pilotes, services, SDK et futurs composants. NovaAuth authentifie la session et [NovaKeyStore](docs/novakeystore/contrat.fr.md) contrôle chaque usage de clé. Vérifier la matrice, les anciens clients et les références FR/EN avant de qualifier une API.

Pour le réseau, suivre le [retrait NovaNet](../components/raccordement/novanet/retrait/README.md). Les deux répertoires mixtes réunissent des fichiers de quatre propriétaires. Vérifier le [verrou](../components/novanet.lock.json) avant toute édition. Utiliser l’assemblage pour les recettes courantes et l’[index historique](../components/raccordement/novanet/retrait/index.md) pour les campagnes antérieures.

## Noyau, ABI et services

Appliquer le [contrat permanent d’extensibilité](docs/principes-extensibilite.md) aux nouvelles représentations, allocations et interfaces. Qualifier séparément capacité matérielle, format, code, quota et capacité mesurée.

- Conserver le micro-noyau Rust `no_std`, la HAL propre à chaque architecture et l’isolation des processus en Ring 3 sur x86_64 et en EL0 sur AArch64. L’ABI est native. Les options inspirées de GNU appartiennent aux programmes utilisateur et n’imposent aucune sémantique POSIX au noyau. [Architecture](README.md) · [ABI native](docs/abi.md) · [Contrat CLI](docs/cli-v0.14.0.md)
- Préserver les sélecteurs, les conventions de retour, les trames IPC et les droits des clients existants. Vérifier la capacité dans la table locale, les droits effectivement délégués et toute la plage mémoire avant la copie. Maintenir les bornes des files et l’effet de la révocation sur les descendants. [Définitions partagées](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/abi/native.rs) · [ABI IPC](docs/ipc-abi.md) · [Invariants de sécurité](docs/ipc-security.md)
- Garder le chemin de stockage en espace utilisateur du client au service NovaFS, puis au service bloc et au pilote VirtIO. Le noyau valide et publie les descripteurs DMA. Le service de fichiers utilise le cœur de `novaFS/` dans l’[assemblage verrouillé](../components/raccordement/README.md) et ses droits propres. Le shell `nsh` délègue aux commandes isolées les objets et opérations sélectionnés. [Stockage bloc](docs/stockage-bloc-v0.10.0.md) · [Intégration du moteur](docs/novafs-integration-v0.11.0.md) · [Espace de noms](docs/namespace-v0.12.0.md)
- Dans la CLI livrée, `cp` et `mv` publient vers un nom libre après résolution du répertoire de destination. Si ce nom est occupé, même une confirmation interactive ne permet pas son remplacement. Conserver les droits IPC existants et écarter tout contournement par suppression puis renommage. Les délégations additionnelles sont distinctes et révocables, pour un répertoire vide nommé ou un arbre de retrait identifié. La remontée et les motifs récursifs relèvent de `nsh` et respectent la racine de session. [Comportement livré et audit du remplacement](docs/cli-v0.15.1.md)
- Garder le même analyseur et le même exécuteur pour le terminal, les fichiers et `nsh -c`. Un appel imbriqué hérite des seules variables exportées. Préserver les bornes de travail, les protections de guillemets, le court-circuit et les délégations par commande. [Contrat des scripts](docs/nsh-scripts-v0.16.0.md)
- Garder `vi` dans un ELF utilisateur isolé. Seul `nsh` lit la réponse de confirmation et sélectionne la nouvelle destination dans la racine autorisée. Une sauvegarde refuse les noms occupés et conserve le tampon après un refus. Les réservations du texte et du journal doivent pouvoir échouer sans perdre le tampon ni la branche de rétablissement. Vérifier visuellement les changements de rendu dans la fenêtre Terminal UTM et rejouer `vi-ecran-test`. [Contrat de présentation](docs/vi-v0.16.2.md#contrat-terminal) Rejouer aussi les bancs `vi-memoire-test` et `vi-volumes-test` lors des modifications de l’éditeur. Pour une source paginée, conserver le handle et la révision ; une lecture ou une sauvegarde ambiguë doit signaler le conflit sans abandonner les modifications locales. Pour une modification de la lecture ou du transport, comparer les temps hors sondes et les compteurs du [banc de performances](docs/vi-v0.16.4.md#reproduire). [Contrat de l’éditeur](docs/vi-v0.16.1.md)

- Pour un long MOUNT, distinguer une réponse de progression de l’octroi de la session. Le délai sans progression demeure borné. Une copie par plage écrit uniquement dans la candidate privée de la délégation active. [Contrats et bancs E/S](docs/es-v0.16.5.md)

Pour toute future intégration des transactions natives, faire contrôler les chemins de délégation et les handles existants par la même autorité de volume. Distinguer livraison IPC, décision NovaFS durable et retrait matériel confirmé. Vérifier les trois SDK et les clients historiques avant d’exposer une opération. L’audit est soumis à la MOE pour décision. [Contrat proposé](https://github.com/NaviStorm/NovaOS/blob/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS/docs/transactions-natives/api.fr.md) · [Recette](https://github.com/NaviStorm/NovaOS/blob/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS/docs/transactions-natives/qualification.md)

Pour les transactions du profil expérimental T1–T6, conserver le point de comparaison file-v2, les trois SDK, les baux 6F/6F.1 et le décompte distinct des dons acquittés, boîtes, dépôts et E/S. [Qualification intégrée T6](https://github.com/NaviStorm/NovaOS/blob/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS/docs/transactions-natives/t6/README.md)

## Démarrage et protection du disque

- L’ISO AArch64 de développement utilise GICv2. Le profil d’installation qualifié utilise UTM 5.0.8, QEMU 10.0.12, un firmware EDK II privé expérimental, TPM CRB, GICv3 sans ITS et le disque VirtIO en INTx. Conserver le refus DMA par défaut dès UEFI. [Machines de développement](README.md#machines-virtuelles) · [Profil UTM qualifié](docs/installer-v0.15.0.md#dma-interruptions-et-régressions)
- À l’installation, seul le support en lecture seule est rattaché au domaine firmware 2 (SID 48). NovaOS rattache la cible au domaine 1 (SID 56) après révocation. Au démarrage autonome, le disque système (SID 56) passe successivement du domaine 2 au domaine 1. Exiger la fin des transferts, le retrait confirmé des traductions et le détachement avant réemploi des cadres. Une révocation incertaine impose la quarantaine. [Qualification de la transition DMA](docs/installer-v0.15.0.md)
- L’installateur exige une cible unique explicitement sélectionnée, entièrement lue et vierge. Après confirmation exacte, il revérifie identité et contenu avant écriture. Une GPT secondaire isolée désigne une installation interrompue si le préfixe est entièrement nul et que la copie correspond au profil NovaOS vérifié. Tout état occupé, incohérent ou indéterminé entraîne un refus sans écriture, FLUSH ni réparation. Pour poursuivre, utiliser un disque neuf. [Classification et contrôles de non-destruction](docs/installer-v0.15.0.md#qualification-des-disques-interrompus)

Les constructions ordinaires de v0.20.0 et l’archive UTM v0.17.0 gardent le chemin classique et le polling. Réserver les profils groupés et l’attente par IRQ aux constructions expérimentales explicites. Distinguer leurs mesures de celles du binaire ordinaire. [Distribution SMP et qualification sur un, deux et quatre vCPU](docs/fusion-smp-v0.17.0.md) · [Activation des profils de stockage](docs/integration-v0.16.6.md)

La découverte matérielle et le pilote EDU disposent de profils de diagnostic explicites. Limiter l’attribution VT-d au groupe EDU directement raccordé au bus racine du Q35 testé, vérifier le drainage du périphérique puis la confirmation des invalidations avant restitution des cadres et conserver les ressources en quarantaine en cas d’incertitude. L’intégrité des pages doit être vérifiée même en l’absence d’IRQ de faute. [Profil matériel et limites de qualification](docs/materiel-phase4-v0.18.0.md)

Le pilote NVMe Ring 3 et son courtier VT-d requièrent le profil explicite `nvme-lab` sur Q35 x86_64. Les essais WRITE/FLUSH portent exclusivement sur le namespace QEMU jetable admis par le bail. Toute écriture sur le SSD physique du Dynabook est interdite. Un CID et un statut NVMe accompagnent une CQE d’erreur identifiée. Un délai expiré ou une faute VT-d sans CQE doit conserver sa propre cause. [Retrait et qualification](docs/nvme-phase3-v0.19.0.md) · [Erreurs du service bloc](docs/nvme-phase2-service-bloc.md)

Les phases 1 et 2 sont intégrées dans `main` avec le numéro de construction 0.20.0. Le SDK Rust a sa propre version, 0.2.0 depuis la phase 2. Le jalon NovaOS v0.20.0 est clos avec la livraison du SDK Rust natif `nova-system` 0.2.0. Emballer et tester le SDK depuis une extraction autonome pour chaque ISA, puis vérifier la reprise du droit de jonction après annulation. Les neuf appels de threads étendent la porte native v1 pour les processus admis par le lanceur applicatif. Le TLS de phase 1 utilise la page attribuée à chaque thread dans l’espace partagé du processus. Le témoin compilé hors dépôt entre au catalogue uniquement avec `thread-probe`. [Contrat et banc de la phase 1](docs/rust-threads-v0.20.0.md) · [Qualification du SDK](docs/rust-sdk-phase2-v0.20.0.md) · [Dossier de clôture](docs/cloture-rust-v0.20.0.md)

## Validation

Depuis la racine, la régression de référence couvre par architecture 25 démarrages, 24 groupes bloc, trois contrôles ELF/processus/IPC et quatre essais CLI. Ajouter le banc spécifique de `nsh`, avec les deux géométries. [Cibles du Makefile](Makefile) · [Résultats par architecture](docs/installer-v0.15.0.md#dma-interruptions-et-régressions)

```sh
make -C novaOS ARCH=aarch64 test elf-test lifecycle-test ipc-races block-test cli-test cli-p9-test nsh-test nsh-scripts-test nsh-terminal-test vi-test
make -C novaOS ARCH=x86_64 test elf-test lifecycle-test ipc-races block-test cli-test cli-p9-test nsh-test nsh-scripts-test nsh-terminal-test vi-test
```

Pour le chemin DMA AArch64, conserver les 11 scénarios DMA/GICv3 et les 23 scénarios de DMA séquentielle. Pour l’installateur, exercer les secteurs de 512 et 4 096 octets, comparer les SHA-256 avant et après refus et relire les données après démarrage autonome. Qualifier séparément l’application UTM et son moteur QEMU. La matrice d’installation publiée couvre l’interface UTM en 512 octets et le moteur dans les deux géométries. [Banc DMA/GICv3](tests/prototype_uefi.py) · [Banc séquentiel](tests/dma_sequentiel.py) · [Matrice d’installation](docs/installer-v0.15.0.md#matrice-de-démarrage-et-persistance)

Pour `ps` et `top`, conserver le droit dédié du lanceur et les deux indices de session. Un PID lu dans une ligne de sortie ne constitue pas un droit. [Contrat de l’observation](docs/abi.md#observation-de-la-session-depuis-v0163)

### Pilotes par famille de contrôleurs

**Cryptographie obligatoire avant v0.30.0 · décision MOA du 4 décembre 2026.** Qualifier l'agilité cryptographique, ML-KEM-768 avec X25519, ML-DSA-65, les signatures hybrides ML-DSA-65 et Ed25519 des exécutables et mises à jour, SSH et TLS 1.3 hybrides, les certificats post-quantiques et le refus des rétrogradations. Intégrer NovaAuth et NovaKeyStore, préserver FIDO2, PIV et YubiKey. Respecter FIPS 203, 204 et 205 selon la primitive. Employer des bibliothèques éprouvées. Vérifier les normes et registres SSH et TLS avant de figer les identifiants. Préparer la migration Secure Boot. Le Secure Boot entièrement post-quantique est reporté après v0.30.0. La refonte attend la validation MOE de l'audit. Ethernet PCIe reste prioritaire pour v0.25.0. [Audit FR](docs/reconciliation-v0300/cryptographie/README.md) · [EN](docs/reconciliation-v0300/cryptographie/README.en.md)

**Connectivité obligatoire avant v0.30.0.** La qualification Ethernet PCIe native reste prioritaire pour clore v0.25.0. Qualifier aussi Ethernet USB-A et USB-C, Wi-Fi interne PCIe et Intel CNVi avec WPA2/WPA3, partage USB Android et iPhone avec appairage iPhone sécurisé. Mutualiser le gestionnaire USB natif et xHCI, la découverte dynamique et la sélection automatique de pilotes par famille en Ring 3 avec confinement DMA/IRQ. Utiliser une pile commune IPv4/IPv6, DHCP, DNS, TCP, UDP et pare-feu. Gérer plusieurs interfaces simultanées, leur sélection automatique ou manuelle et le basculement. Documenter dépendances, protocoles et licences des firmwares par variante. Toute activation physique reste soumise à une autorisation distincte. [Critères de qualification](docs/reconciliation-v0300/connectivite.md)

Développer un pilote utilisateur par famille de contrôleurs compatibles. Mutualiser le transport et les mécanismes communs. Sélectionner la variante selon les identifiants de bus, la révision, les capacités et les errata documentés. Les particularités de carte exigent une preuve propre. Conserver un inventaire versionné des identifiants de référence et distinguer reconnaissance, profil implémenté, qualification sur modèle et qualification physique. Refuser toute activation dont le profil ou le confinement reste incertain. Documenter les sources primaires, leur version et leur licence pour chaque famille.


### Niveaux d’admission des pilotes

Pour chaque famille, consigner séparément les preuves et les refus des sept étapes suivantes.

1. Découvrir les identités, révisions et chemins sans activer les fonctions.
2. Attribuer la plage CPU/MMIO par le décodeur, les traductions et les exclusions indépendantes.
3. Lire les seuls registres passifs documentés sans effet de bord. Vérifier les permissions, la stabilité et le retrait des mappings.
4. Prouver la propriété DMA, tous les identifiants et alias, l’isolation des domaines, les permissions, le drainage et la révocation.
5. Prouver séparément les sources IRQ, leur routage, leur masquage et leur purge.
6. Exiger une remise exclusive liée au démarrage, au périphérique et à ses ressources, y compris le PHY et les transactions héritées.
7. Activer uniquement sur délégation explicite après vérification de toutes les dépendances applicables.

Un doute bloque les opérations qui en dépendent. Maintenir une observation inférieure seulement si son indépendance est démontrée. Aucun niveau ne délègue implicitement le suivant. En cas de retrait incertain, arrêter et conserver la quarantaine. Distinguer les preuves de modèle des mesures matérielles.
