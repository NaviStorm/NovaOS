# Consignes communes au monorepo

## Reprendre le travail

- Au début d’une tâche et après une reprise de contexte, vérifier la branche, les modifications locales et le commit complet avec `git status --short --branch` et `git rev-parse HEAD`. Si la référence du mandat a changé, examiner les commits intervenus et préserver le travail présent.
- Avant de travailler dans un composant, lire ses consignes locales. Pour un changement qui traverse la frontière entre système et stockage, lire les deux fichiers et vérifier le contrat des deux côtés. [Consignes NovaOS](novaOS/AGENTS.md) · [Consignes NovaFS](novaFS/AGENTS.md)
- Travailler et répondre en français, avec concision, sans introduction ni conclusion. Pour une réponse de code, fournir uniquement le bloc nouveau ou corrigé. Expliquer la cause d’un bug corrigé et fournir les bilans expressément demandés.

## Développement, intégration et stockage

Développer dans le dépôt principal `OS/`, sur une branche dédiée au chantier. Garder la même branche entre les phases. Réserver un worktree sous `OS-worktrees/` aux développements parallèles et aux travaux suspendus qui doivent conserver leur état local.

Après validation MOE, intégrer la lignée qualifiée dans `main` selon l’autorisation de publication applicable. Vérifier le SHA distant sur GitHub. Avant de retirer une branche locale intermédiaire, vérifier que sa pointe est intégrée et que les commits locaux, HEAD détachés et modifications de tous ses worktrees restent récupérables. Retirer les worktrees terminés après contrôle des fichiers suivis, non suivis, ignorés, des processus, des consommateurs et des preuves restaurables.

### Cycle de vie des branches du monorepo

Pour NovaOS, NovaFS et tout futur composant, viser **une à trois branches de développement actives hors `main`**. Réutiliser la branche du chantier d’une phase à l’autre. Recenser chaque branche suspendue avec son motif, son état de reprise et ses dépendances.

Après chaque intégration validée, actualiser les références GitHub et comparer les SHA locaux et distants. Vérifier par ascendance que chaque pointe à retirer est accessible depuis une référence durable conservée. Contrôler les protections, les pull requests, les publications, les worktrees, leurs changements locaux, les branches dépendantes et les preuves de qualification. Une identité de contenu après squash ou cherry-pick laisse l’ascendance à démontrer.

Lorsque ces contrôles sont satisfaits, supprimer la branche devenue inutile localement et sur GitHub. Utiliser une suppression locale sans forçage et conditionner la suppression distante au SHA vérifié. Actualiser ensuite les références de suivi et contrôler les pointes conservées. Garder toute branche suspendue sans décision spécifique de retrait, ainsi que toute branche protégée ou dont une dépendance reste incertaine.

Dans chaque rapport de clôture, indiquer le nombre de branches locales et GitHub, le nombre de chantiers actifs et les motifs de tout dépassement de l’objectif. La conservation de l’historique, des travaux et des preuves prime sur la cible numérique.

### Cycle de vie des worktrees et des compilations

Appliquer cette organisation à tous les composants du monorepo.

| Répertoire | Usage permanent |
|---|---|
| `OS/` | Dépôt principal, sources et rapports publiables. |
| `OS-worktrees/` | Uniquement les worktrees Git encore nécessaires. Viser un à trois worktrees secondaires lorsqu’un travail parallèle le justifie. Aucun minimum si le dépôt principal suffit. |
| `OS-build/` | Compilations, caches, restaurations de contrôle et fichiers temporaires de campagne. |
| `OS-archives/` | Preuves indispensables, archives privées vérifiées et ressources historiques nécessaires à la reprise. |

Ne plus créer de répertoire historique, de cible de compilation ni de dépôt de preuves dans `OS-worktrees/`. Pour chaque dépendance ancienne qui impose encore un chemin, consigner le consommateur, le responsable du retrait et la condition de migration. Réexaminer cette exception à la reprise du banc concerné. Un lien de transition ne doit ni masquer une nouvelle accumulation ni contourner un contrôle de chemin réel.

À la clôture, retirer les temporaires vérifiés inutiles. Réutiliser les preuves et sauvegardes existantes, archiver seulement les différences nécessaires et vérifier la restauration avant retrait. Une branche suspendue utile peut subsister sans copie de travail permanente. Séparer dans le bilan les suppressions, les déplacements sur le même volume, les tailles logiques, les blocs alloués et la variation du disponible réel.

Avant de créer un worktree, chercher à réutiliser le dépôt principal ou un worktree existant. Consigner le besoin de parallélisme ou de suspension qui justifie toute création. Après validation, retirer les worktrees terminés par `git worktree remove`, après les contrôles de dépendances et de restauration décrits ci-dessous.

Pour mettre un chantier suspendu en archive, restaurer sur un emplacement privé distinct le commit, l’index, les changements locaux, les fichiers hors Git indispensables et la configuration de reprise. Vérifier les SHA-256, les liens, les métadonnées nécessaires et les consommateurs des chemins avant tout retrait. Conserver en place le chantier si un contrôle échoue. La branche suspendue relève d’une décision de retrait distincte.

Compiler exclusivement dans `OS-build/`, sauf exception documentée indiquant le banc, son besoin et la condition de retrait. Nettoyer les intermédiaires après chaque campagne. Mesurer l’occupation et l’espace disponible avant et après chaque mandat. Dans le bilan, inventorier les branches et les worktrees, distinguer les actifs, les suspendus et les archives, et justifier chaque dépassement des objectifs. Viser moins de 30 Gio de données de travail courantes, hors archives et chantiers suspendus justifiés.

### Ressources de développement

Viser 1 à 3 branches de développement actives, 0 à 3 worktrees actifs et 20 Gio de compilations et caches courants. Le budget initial d’archivage externe est de 100 Gio. Ces objectifs de gestion admettent des dépassements justifiés. Consigner le motif, le volume et la prochaine revue. Maintenir au moins 30 Gio disponibles sur le disque interne.

Placer les nouvelles compilations hors du dépôt dans le répertoire frère `OS-build/`. Réutiliser les caches compatibles par chaîne d’outils, architecture, profil et options. Isoler les cibles pour les essais qui le nécessitent. Pour les bancs historiques qui vérifient le chemin réel de `OS-worktrees/tmp/`, préserver les entrées de reprise indispensables et migrer le chemin vers `OS-build/` avant toute nouvelle accumulation. Nettoyer à la fin de chaque utilisation exceptionnelle. Ne pas placer de preuves permanentes dans un temporaire.

À chaque mandat, mesurer les occupations avant et après. Proportionner la qualification aux composants et interfaces modifiés. Réutiliser les preuves dont la provenance et la portée restent valides. À la clôture, conserver les seuls éléments nécessaires et supprimer les compilations et temporaires devenus inutiles, y compris après échec.

Vérifier l’identité et le montage du support de sauvegarde avant écriture. Sur le SSD autorisé, organiser `NovaOS/archives/` par qualification, `NovaOS/suspended/` par chantier suspendu et `NovaOS/backups/` par opération de reprise. Préserver la confidentialité des secrets et des travaux privés. Avant suppression de leur emplacement d’origine, vérifier une copie indépendante, ses empreintes, les métadonnées nécessaires et une restauration effective.

### Essais physiques passifs

Pour un essai passif autorisé, vérifier le SHA-256 de l’image source, identifier le support USB et photographier le diagnostic. La relecture SHA-256 intégrale du support après écriture et la vérification du retour sous Windows sont facultatives. Inscrire dans le relevé chaque contrôle effectué, omis ou non communiqué. Les essais matériels actifs et les installations natives conservent leurs propres critères et nécessitent leur autorisation.

### Autorisation permanente des magasins inactifs Q35 et ArmVirt/GICv2

Jusqu’à révocation explicite, la MOA et la MOE autorisent, pour tous les mandats NovaOS en laboratoire QEMU, la création et l’utilisation d’une seule copie temporaire du magasin OVMF 5M **inactif** par campagne, sans nouvelle demande d’approbation. Pour les non-régressions AArch64 sur ArmVirt/GICv2, la même autorisation permanente couvre une seule copie temporaire distincte du magasin EDK II ArmVirt inactif par campagne. Vérifier la concordance du GIC du noyau et de la VM. Réutiliser la même copie par profil pour tous ses démarrages.

- Garder les magasins originaux strictement en lecture seule et relever leurs empreintes avant la campagne.
- Utiliser le verrou QEMU partagé pour la création, chaque utilisation et le retrait de la copie. Contrôler l’intégrité de `PK`, `KEK`, `db` et `dbx` avant et après **chaque démarrage**, y compris en cas d’échec.
- Limiter les écritures sur la copie aux variables ordinaires déjà qualifiées et, sur Q35 uniquement, aux deux initialisations OVMF admises, `certdb=04000000` et `VendorKeysNv=01`. Arrêter les essais en cas d’écart et en conserver la preuve.
- En fin de campagne, y compris après un échec, supprimer la copie temporaire et vérifier les empreintes finales des originaux. Consigner les contrôles, le retrait et la libération du verrou.

Toute opération hors de ce périmètre exige une autorisation distincte, notamment l’utilisation d’un magasin Secure Boot actif ou une intervention sur un firmware UEFI physique.

### Images de campagne

Après chaque campagne, y compris après un échec, supprimer les images temporaires dès que leurs dépendances ont été vérifiées. Contrôler les lecteurs de chaque VM à conserver, les supports externes, les chaînes QCOW2 dans les deux sens (images de base et dépendants), les fichiers de données externes et les chemins utilisés par les chantiers suspendus. Consigner les chemins dont la propriété reste incertaine et poursuivre les retraits indépendants.

L’archivage systématique des images de qualification est interdit. Pour une campagne reproductible, garder les scripts, versions, paramètres, journaux utiles, résultats et empreintes SHA-256 qui permettent de reproduire et de vérifier le résultat. Réutiliser les preuves vérifiées déjà disponibles. Pour chaque image conservée durablement, inscrire son chemin, son rôle, sa taille allouée, la VM, la livraison ou la qualification qui en dépend, ainsi que la condition permettant de la retirer. Documenter pourquoi les preuves minimales ne suffisent pas lorsqu’une image constitue un contre-exemple irremplaçable.

### Clôture des campagnes CodexDev pour NovaOS et NovaFS

Ces règles s’appliquent à toute tâche NovaOS ou NovaFS et aux campagnes communes.

- Avant chaque compilation ou campagne, mesurer l’espace réellement disponible sur le volume de travail et prévoir le pic de construction. Maintenir **au moins 30 Gio libres** durant les travaux. Si le pic prévu empiète sur la réserve ou si elle est franchie, suspendre proprement ses propres compilations et essais, signaler la mesure et rétablir la réserve avant reprise.
- À la fin de **chaque campagne et de chaque phase**, contrôler les processus et le verrou QEMU, vérifier les preuves archivées et leurs empreintes, puis nettoyer les intermédiaires reproductibles devenus inutiles. Préserver les sources, les changements locaux, les binaires qualifiés non reproductibles, les preuves historiques et les fichiers encore nécessaires à un travail en cours. Consigner le périmètre retiré et l’espace disponible avant et après (`df -k`, 1 Gio = 1 048 576 Kio). Le volume logique des fichiers clairsemés ou partagés ne mesure pas le gain réel.
- Après chaque campagne, y compris en cas d’échec ou d’interruption définitive, sélectionner les seules preuves indispensables (entrées identifiables, empreintes, résultats, limites et contre-exemples), les archiver dans l’emplacement durable prévu et vérifier leur relecture. **L’archivage permanent dans `OS-worktrees/tmp/` est interdit.** Réserver le dépôt aux preuves publiables et conserver les données privées dans l’archive privée autorisée du projet.
- Recenser les sorties de la campagne dès leur création. Après conservation des preuves, supprimer les compilations intermédiaires, images temporaires et répertoires privés devenus inutiles. Prévoir ce nettoyage également sur le chemin d’échec. Avant une suppression, vérifier qu’aucun processus ni aucune campagne en cours ou suspendue ne dépend du chemin. Conserver notamment les sources, correctifs, outils, binaires qualifiés et données de reprise indispensables à NovaAuth R2.
- Pour chaque worktree terminé, contrôler son état, ses fichiers non suivis et ignorés, ses dépendances entrantes (scripts, autres worktrees, chantiers suspendus), puis comparer son commit complet à la référence effectivement publiée. Une fois ces contrôles satisfaits et les preuves archivées, le retirer avec `git worktree remove` sans forçage. Si un contrôle manque, conserver le worktree et consigner la dépendance ou la publication en attente. La clôture comprend une dernière mesure de l’espace libre.
- Pour éviter de synchroniser les temporaires, proposer à Thierry la désélection de **ce seul sous-répertoire** dans les règles de synchronisation par dossier de la tâche Synology Drive, si le client et son mode le permettent. Vérifier le chemin exact et que les worktrees et archives restent sélectionnés. Toute modification des réglages de synchronisation exige une demande distincte. [Règles de sélection des dossiers Synology](https://kb.synology.com/DSM/tutorial/Why_are_files_not_synced_between_Synology_Drive_and_Drive_desktop_application)

## Extensibilité des ressources · règle permanente

Pour tout composant présent ou futur de NovaOS et NovaFS, découvrir les ressources, allouer selon les ressources admises et gérer explicitement l’épuisement. Préserver une image générique par architecture et le faible coût sur petite machine. Vérifier tailles, unités, alignements, conversions et débordements avant accès ou allocation. Prendre en compte les identifiants et plages discontinus, les extensions matérielles et la contention à grande échelle.

En conception, en revue et en qualification, classer chaque borne selon sa cause matérielle, normative, d’implémentation, administrative ou son statut de capacité mesurée. Justifier les quotas de sécurité et leur configurabilité. Pour chaque plafond provisoire, consigner source, impact, comportement au dépassement, stratégie d’évolution et jalon. Les seuils d’essai, dont 1 024 CPU avant v0.30.0, restent des minima de qualification. Appliquer ces contrôles aux nouvelles contributions et auditer les composants existants lors des jalons correspondants. [Principes et grille de revue](novaOS/docs/principes-extensibilite.md)

## Contrats publics et publication · règle permanente

NovaOS v0.30.0 est la première pré-stable autonome. Le périmètre gelé comprend installation native physique, serveur complet, développement et auto-compilation sous NovaOS, SDK FR/EN et compatibilité binaire ascendante dès cette version. Affecter toute nouveauté au post-stable par défaut. Suivre les dépendances critiques, les risques et la dette à chaque revue. [Décision et preuves de sortie](novaOS/docs/reconciliation-v0300/jalon-prestable.md)

Conserver les versions d’introduction, de disponibilité, de stabilisation, de dépréciation et de retrait avec leur provenance, les éditions antérieures et les retraits effectifs. Consigner les inconnues et séparer les cibles planifiées des livraisons. À chaque livraison native contrôler les 24 mois calendaires et, dès v0.30.0, le rejeu des anciens binaires sur les deux ISA. [Contrôle reproductible](novaOS/docs/api-publiques/catalogue/reproduction.md)

Maintenir un catalogue bilingue versionné de toutes les API publiques documentées de Linux, POSIX, macOS et Windows, ainsi que des principaux frameworks et standards associés, pour toute couche présente ou future. Tracer par symbole l’éditeur, l’édition, les droits de réutilisation, le comportement, le fournisseur natif, les lacunes et la qualification effective. NovaCompatPOSIX, NovaCompatDarwin et NovaCompatWin32 sont des bibliothèques utilisateur optionnelles, chargées à la demande sur les seules API natives. Vérifier les capacités, le partage du code en lecture seule, le coût nul des couches inutilisées et le surcoût des couches utilisées. [Catalogue FR](novaOS/docs/api-publiques/catalogue/README.md) · [EN](novaOS/docs/api-publiques/catalogue/README.en.md)

NovaOS, NovaFS, NovaAuth, NovaKeyStore, NovaGPU, NovaWM, NovaUI, bibliothèques, SDK, pilotes, services, outils et tout composant futur relèvent du même contrat. Recenser chaque interface, son fournisseur, sa preuve, son autorité, sa version et sa décision dans le registre. Une API validée exige la même référence complète FR/EN, un exemple compilable, une recette de sécurité et de compatibilité sur les ISA admises. Séparer ABI noyau, IPC, service, ABI C et bindings. Préserver les binaires stables par architecture à partir de v0.30.0. Toute dépréciation maintient l’API fonctionnelle au moins 24 mois avec avis et migration FR/EN. Seule une décision explicite de la MOA peut autoriser une dérogation. Ces règles couvrent aussi manuels, aide, SDK, interfaces, erreurs affichées et notes de version. [Contrat FR](novaOS/docs/api-publiques/contrat.fr.md) · [English](novaOS/docs/api-publiques/contrat.en.md) · [Portes de validation](novaOS/docs/api-publiques/recette.md)

NovaKeyStore est le gardien natif des clés et secrets, distinct de NovaAuth et obligatoire avant v0.30.0. Exiger droits distincts de lecture, usage et administration, contrôle par clé, service et opération, non-exportabilité privée par défaut, protection mémoire/DMA et preuve du niveau de garde. Les sauvegardes suivent la politique de chaque clé. Root n’obtient aucun accès implicite. [Contrat NovaKeyStore FR/EN](novaOS/docs/novakeystore/contrat.fr.md)

Avant toute publication, examiner **toutes** les URL de push et les réécritures Git effectives, sans exposer de secrets. Pousser par URL GitHub explicite avec un seul refspec de branche et vérifier le SHA sur la même URL. GitHub est la seule destination autorisée. Vérifier que le workflow historique de synchronisation demeure désactivé. [Incident 6C et procédure](novaOS/docs/api-publiques/recette.md#publication)

## Pilotes matériels par famille

**Cryptographie obligatoire avant v0.30.0 · décision MOA du 4 décembre 2026.** Qualifier l'agilité cryptographique, ML-KEM-768 avec X25519, ML-DSA-65, les signatures hybrides ML-DSA-65 et Ed25519 des exécutables et mises à jour, SSH et TLS 1.3 hybrides, les certificats post-quantiques et le refus des rétrogradations. Intégrer NovaAuth et NovaKeyStore, préserver FIDO2, PIV et YubiKey. Respecter FIPS 203, 204 et 205 selon la primitive. Employer des bibliothèques éprouvées. Vérifier les normes et registres SSH et TLS avant de figer les identifiants. Préparer la migration Secure Boot. Le Secure Boot entièrement post-quantique est reporté après v0.30.0. La refonte attend la validation MOE de l'audit. Ethernet PCIe reste prioritaire pour v0.25.0. [Audit FR](novaOS/docs/reconciliation-v0300/cryptographie/README.md) · [EN](novaOS/docs/reconciliation-v0300/cryptographie/README.en.md)

**Connectivité obligatoire avant v0.30.0.** La qualification Ethernet PCIe native reste prioritaire pour clore v0.25.0. Qualifier aussi Ethernet USB-A et USB-C, Wi-Fi interne PCIe et Intel CNVi avec WPA2/WPA3, partage USB Android et iPhone avec appairage iPhone sécurisé. Mutualiser le gestionnaire USB natif et xHCI, la découverte dynamique et la sélection automatique de pilotes par famille en Ring 3 avec confinement DMA/IRQ. Utiliser une pile commune IPv4/IPv6, DHCP, DNS, TCP, UDP et pare-feu. Gérer plusieurs interfaces simultanées, leur sélection automatique ou manuelle et le basculement. Documenter dépendances, protocoles et licences des firmwares par variante. Toute activation physique reste soumise à une autorisation distincte. [Critères de qualification](novaOS/docs/reconciliation-v0300/connectivite.md)

Pour chaque nouveau pilote NovaOS, sélectionner dynamiquement une famille puis un profil de révision, de capacités et d’errata. Mutualiser le protocole et les mécanismes communs aux variantes. Conserver la provenance des tables de référence et distinguer dans les manifestes, les rapports et la documentation les identités recensées, les profils implémentés, les essais sur modèle et les qualifications physiques. Une correspondance incertaine laisse le périphérique inactif. [Règles des pilotes NovaOS](novaOS/AGENTS.md#pilotes-par-famille-de-contrôleurs)

## Composants et décisions

- `novaOS/` contient le micro-noyau, la HAL, l’ABI native, les services et les pilotes. `novaFS/` possède le moteur portable, le format disque et son laboratoire. `components/` contient `nsh`, les commandes et leur bibliothèque. `distribution/` rassemble les livraisons. Préserver les workspaces et les licences respectives, MIT pour NovaOS et les composants CLI, MPL-2.0 pour NovaFS. [Organisation du dépôt](README.md) · [Composants utilisateur](components/README.md) · [Distribution](distribution/README.md)
- Pour établir ce qui est livré, recouper le manifeste, le chemin réellement utilisé et le rapport de livraison. Pour une qualification, préciser le profil et le modèle de panne exercés. En cas d’écart, dater les résultats et retrouver l’arbitrage applicable. Signaler tout désaccord encore ouvert. Le VFS générique est une proposition. NovaUI et les mises à jour du système hybride immuable figurent dans la feuille de route. [Proposition VFS](novaFS/docs/vfs-architecture.md) · [Feuille de route](README.md#feuille-de-route)
- Les manifestes et bannières 0.20.0 identifient les sources NovaOS après intégration des phases 1 et 2 dans `main`. Le SDK Rust porte la version 0.2.0. Le jalon NovaOS v0.20.0 est clos avec la livraison du SDK Rust natif `nova-system` 0.2.0. Ces sources utilisent NovaFS v0.9.13 P9. L’archive UTM qualifiée est en v0.17.0. Leurs versions, le numéro d’ABI et le format disque évoluent séparément. Une rupture de compatibilité, une extension des droits existants ou l’intégration d’un prototype exige un arbitrage qui couvre ce changement. Les délégations de retrait nommées 7 et 8 remontent à v0.15.1. Les variables exportées se transmettent entre appels de `nsh` dans le processus du terminal. L’[éditeur vi](novaOS/docs/vi-v0.16.2.md) enregistre uniquement vers un nom libre ; le choix d’un autre nom pendant l’édition passe par le dialogue privé avec `nsh`. NovaFS P10, PC1 en production et le remplacement d’une destination exigent un autre arbitrage. Actualiser ces repères lors d’une nouvelle livraison validée. [Dossier de clôture v0.20.0](novaOS/docs/cloture-rust-v0.20.0.md) · [Moteur de scripts](novaOS/docs/nsh-scripts-v0.16.0.md) · [Contrat des commandes](novaOS/docs/cli-v0.15.1.md) · [Installation publiée](novaOS/docs/fusion-smp-v0.17.0.md#installation-dans-utm) · [Décision sur la publication transactionnelle](novaFS/docs/novafs-publication-conditionnelle.md#régressions-et-arbitrage)

Le dossier de clôture T1–T6 fait référence pour le profil transactionnel expérimental. Soumettre toute intégration à la décision de la MOE. Tout nouveau lot exige une décision explicite de la MOA. [Dossier T6](novaFS/docs/transactions-natives/t6/README.md)

## Collectes matérielles permanentes

Après contrôle de provenance, d’intégrité, de confidentialité et des droits de redistribution, conserver les références matérielles dans `main` par commit documentaire indépendant. En cas de droits incertains, archiver les originaux en privé et publier la projection factuelle et les fixtures synthétiques identifiées. Créer ensuite la branche technique depuis ce nouveau `main`. Les développements requièrent leur propre validation MOE. [Registre matériel](novaOS/tests/fixtures/hardware/README.md)

## Non-régression de chaque livraison NovaOS

Pour qualifier la mémoire sous QEMU, maintenir une matrice de **384 Mio, 4, 16, 32, 64 et 128 Gio**. Choisir les points et les témoins selon le chemin modifié. Consigner les tailles exercées, les résultats réutilisés, les omissions motivées et les contraintes de l’hôte. Concentrer la campagne complète sur le candidat final et cibler les variations de RAM. Voir la [stratégie mémoire et le retour R05](novaOS/docs/validation/v025-r05-msi/memoire.md).

Exécuter de nouveau les tests critiques à chaque livraison et exercer toutes les entrées du menu de démarrage. Distinguer dans le rapport les observations nouvelles, les preuves historiques et les tests non exécutés avec leur motif. Ajouter un test automatisé permanent pour chaque anomalie corrigée et identifier le premier commit fautif lorsque les preuves le permettent. Toute régression connue bloque la fusion. Avant de fusionner un changement affectant le démarrage physique, obtenir la validation des scénarios sur le MSI et le Dynabook. Les autorisations permanentes des bancs Q35 et ArmVirt/GICv2 s’appliquent.

## Validation et commits

- Exécuter les suites applicables au changement sur les deux architectures selon les consignes locales. Distinguer invités QEMU, exécution Darwin ARM64 native, x86_64 sous Rosetta et application UTM. Consigner le commit, les commandes, les profils, les résultats observés et la raison de tout essai non exécuté. Pour une modification documentaire, vérifier les références, les commandes et la portée des affirmations.
- Committer les changements de code validés sur la branche convenue. Respecter le libellé demandé. À défaut, les commits récents emploient `<composant> vX.Y.Z — <objet>` et précisent `Audit` ou `Spécification` pour ces travaux. Un audit conserve la version qu’il examine. Avant livraison, contrôler le diff indexé, son périmètre et `git diff --cached --check`, puis vérifier le `HEAD` et l’état du dépôt après le commit.
