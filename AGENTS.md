# Consignes communes au monorepo

## Reprendre le travail

- Au début d’une tâche et après une reprise de contexte, vérifier la branche, les modifications locales et le commit complet avec `git status --short --branch` et `git rev-parse HEAD`. Si la référence du mandat a changé, examiner les commits intervenus et préserver le travail présent.
- Avant de travailler dans un composant, lire ses consignes locales. Pour un changement qui traverse la frontière entre système et stockage, lire les deux fichiers et vérifier le contrat des deux côtés. [Consignes NovaOS](novaOS/AGENTS.md) · [Consignes NovaFS](novaFS/AGENTS.md)
- Travailler et répondre en français, avec concision, sans introduction ni conclusion. Pour une réponse de code, fournir uniquement le bloc nouveau ou corrigé. Expliquer la cause d’un bug corrigé et fournir les bilans expressément demandés.

## Worktrees additionnels et preuves

Le dépôt principal conserve son emplacement `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS`. Créer tous les worktrees Git additionnels de NovaOS exclusivement sous `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/`. Placer les temporaires de développement jetables dans le sous-répertoire frère `OS-worktrees/tmp/`. Ne créer volontairement aucun fichier de travail NovaOS dans `/tmp` ou `/private/tmp`. Cette politique concerne les outils de développement sur macOS. Le futur `tmp` des applications dans NovaOS relève du contrat du système invité.

- Conserver les journaux, images disque, traces et résultats nécessaires aux qualifications. Toute preuve à conserver, y compris les traces, mesures et artefacts nécessaires à la reproduction, doit avoir une copie durable hors de `/tmp`, de `/private/tmp` et de `OS-worktrees/tmp/`. Vérifier son emplacement physique, son existence, sa lisibilité et son SHA-256 en lisant ses octets. Une empreinte publiée seule ne sauvegarde pas le fichier.
- Avant un déplacement, relever le chemin, la branche, le HEAD et l’état des fichiers suivis, non suivis et ignorés. Inventorier les preuves et calculer leurs SHA-256. Vérifier qu’aucune tâche, VM ni aucun processus n’utilise le worktree ou ses images. Reporter le déplacement en cas de doute.
- Utiliser `git worktree move` sans forcer. Préserver les permissions, les liens, les métadonnées Git et les modifications locales. À destination, relire les preuves, recalculer leurs SHA-256 et comparer les inventaires et références Git. Consigner les écarts et conserver les originaux si la migration est bloquée.

### Temporaires des outils macOS

Pour chaque commande, compilation ou test NovaOS, définir ces variables dans le processus de travail et ses descendants. Laisser la configuration de macOS, du shell et de Git globale intacte.

```sh
export NOVAOS_TMPDIR="/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/tmp"
mkdir -p "$NOVAOS_TMPDIR"
export TMPDIR="$NOVAOS_TMPDIR/"
```

- Fournir le chemin explicitement lorsqu’un outil expose un paramètre de répertoire temporaire. Vérifier qu’il est accessible en écriture dans le contexte effectif. Python peut sélectionner une autre racine si le bac à sable refuse le chemin. Plusieurs bancs du dépôt utilisent `TemporaryDirectory(dir=BUILD)` et le constructeur d’ISO donne un chemin explicite à `mktemp`. Contrôler séparément ces chemins et signaler les outils qui imposent le leur. Les caches internes de macOS ou de dépendances peuvent suivre leurs propres règles.
- Vérifier que `OS-worktrees/tmp/` reste hors de tout worktree. Limiter un nettoyage à des éléments identifiés comme jetables après la fin des tests, absence d’utilisateur actif et vérification des archives. Conserver les fichiers en cas de doute.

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

## Composants et décisions

- `novaOS/` contient le micro-noyau, la HAL, l’ABI native, les services et les pilotes. `novaFS/` possède le moteur portable, le format disque et son laboratoire. `components/` contient `nsh`, les commandes et leur bibliothèque. `distribution/` rassemble les livraisons. Préserver les workspaces et les licences respectives, MIT pour NovaOS et les composants CLI, MPL-2.0 pour NovaFS. [Organisation du dépôt](README.md) · [Composants utilisateur](components/README.md) · [Distribution](distribution/README.md)
- Pour établir ce qui est livré, recouper le manifeste, le chemin réellement utilisé et le rapport de livraison. Pour une qualification, préciser le profil et le modèle de panne exercés. En cas d’écart, dater les résultats et retrouver l’arbitrage applicable. Signaler tout désaccord encore ouvert. Le VFS générique est une proposition. NovaUI et les mises à jour du système hybride immuable figurent dans la feuille de route. [Proposition VFS](novaFS/docs/vfs-architecture.md) · [Feuille de route](README.md#feuille-de-route)
- Les manifestes et bannières 0.20.0 identifient les sources NovaOS après intégration des phases 1 et 2 dans `main`. Le SDK Rust porte la version 0.2.0. Le jalon NovaOS v0.20.0 est clos avec la livraison du SDK Rust natif `nova-system` 0.2.0. Ces sources utilisent NovaFS v0.9.13 P9. L’archive UTM qualifiée est en v0.17.0. Leurs versions, le numéro d’ABI et le format disque évoluent séparément. Une rupture de compatibilité, une extension des droits existants ou l’intégration d’un prototype exige un arbitrage qui couvre ce changement. Les délégations de retrait nommées 7 et 8 remontent à v0.15.1. Les variables exportées se transmettent entre appels de `nsh` dans le processus du terminal. L’[éditeur vi](novaOS/docs/vi-v0.16.2.md) enregistre uniquement vers un nom libre ; le choix d’un autre nom pendant l’édition passe par le dialogue privé avec `nsh`. NovaFS P10, PC1 en production et le remplacement d’une destination exigent un autre arbitrage. Actualiser ces repères lors d’une nouvelle livraison validée. [Dossier de clôture v0.20.0](novaOS/docs/cloture-rust-v0.20.0.md) · [Moteur de scripts](novaOS/docs/nsh-scripts-v0.16.0.md) · [Contrat des commandes](novaOS/docs/cli-v0.15.1.md) · [Installation publiée](novaOS/docs/fusion-smp-v0.17.0.md#installation-dans-utm) · [Décision sur la publication transactionnelle](novaFS/docs/novafs-publication-conditionnelle.md#régressions-et-arbitrage)

Le dossier de clôture T1–T6 fait référence pour le profil transactionnel expérimental. Soumettre toute intégration à la décision de la MOE. Tout nouveau lot exige une décision explicite de la MOA. [Dossier T6](novaFS/docs/transactions-natives/t6/README.md)

## Validation et commits

- Exécuter les suites applicables au changement sur les deux architectures selon les consignes locales. Distinguer invités QEMU, exécution Darwin ARM64 native, x86_64 sous Rosetta et application UTM. Consigner le commit, les commandes, les profils, les résultats observés et la raison de tout essai non exécuté. Pour une modification documentaire, vérifier les références, les commandes et la portée des affirmations.
- Committer les changements de code validés sur la branche convenue. Respecter le libellé demandé. À défaut, les commits récents emploient `<composant> vX.Y.Z — <objet>` et précisent `Audit` ou `Spécification` pour ces travaux. Un audit conserve la version qu’il examine. Avant livraison, contrôler le diff indexé, son périmètre et `git diff --cached --check`, puis vérifier le `HEAD` et l’état du dépôt après le commit.
