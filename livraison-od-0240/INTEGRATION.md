# OD — intégration indépendante soumise à la MOE

[English](INTEGRATION.en.md). Branche unique : `codex/od-natif-0240`. Destination autorisée : dépôt historique `NaviStorm/NovaOS`. Aucun transfert de dépôt, aucune écriture dans NovaOS-Foundation, aucun tag et aucune fusion main dans ce mandat.

## Lots conservés

- Portage initial restauré depuis la lignée de `76ff8b9b7a0173c1b5347fec52d3deabfe6a9891`, sans retour à l’ancien état 855d1be.
- `33bfa7c67cc805b56ccb81619774ee54005b2fcb` : lot partagé de 40 fichiers, comprenant l’extension IPC, la consultation documentaire et les non-régressions mémoire. Son intégration reste en attente. Les cinq fichiers noyau sont gelés par empreinte.
- `4879391fc2c2d9a92cc7799194e716f6b6023df9` : correctif propre à l’adaptateur Darwin d’OD, descripteurs hérités fermés et propagation des erreurs de sortie.
- Bancs et rapports OD : commits de qualification séparés, sans changement du noyau.

La branche contient une actualisation explicite depuis main publié `e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9`. Elle ne reprend pas les modifications locales du checkout Ethernet ni le candidat non publié. Une publication de cette branche ne constitue pas l’approbation du lot partagé.

## OD peut-il fonctionner sans nouveau noyau ?

Oui pour le moteur, la version macOS, les formats, les fichiers natifs délégués et les sorties des pipes exercées dans le laboratoire historique. Les ELF qualifiés n’invoquent pas IPC_PIPE_READ. Leur exécution sur le noyau historique constitue une preuve directe de cette indépendance, dans le périmètre des cas effectivement réussis.

Non pour revendiquer dès maintenant la totalité du comportement GNU sur une entrée native partagée entre lecteurs. L’interface historique retire un message entier de 128 octets maximum et n’offre pas de restitution du suffixe. OD ou nova-system peut garder des octets pour ses appels suivants, mais pas les remettre à la disposition d’un autre client après sa terminaison. Le noyau actuel n’installe qu’un lecteur par pipe. Le nouveau sélecteur conserve le suffixe dans la file mais ne fournit pas, à lui seul, un partage de descripteur ni un transfert de lecteur. L’adaptateur OD ne l’utilise pas encore.

Deux voies restent soumises à l’architecture : admettre et terminer la solution partagée proposée, ou fournir un courtier Ring 3 persistant et sa route. Aucune nécessité absolue de modifier le noyau n’est démontrée. Aucun repli silencieux ni nouveau rôle statique OD n’est proposé.

## Réserves qui ne sont pas levées par le laboratoire

Le lancement générique signé utilisé par le banc historique n’est pas le chemin de lancement ordinaire de nsh. La résolution ordinaire des programmes, les entrées déléguées et la transmission du contexte de lancement doivent être qualifiées comme un lot d’intégration distinct. La route `od --help`, `od --version`, `man od` est qualifiée séparément, sans capacité métier ni écriture P9 ; cela ne prouve pas l’installation d’OD comme commande métier ordinaire.

Le contrat historique limite le transport à 32 arguments UTF-8 et 2 560 octets. Il ne transmet pas les drapeaux LANG/POSIXLY_CORRECT décodables par le client récent. Le lecteur natif emploie la classification ASCII ; ses erreurs de capacités et sa terminaison ne sont pas les signaux POSIX de Darwin. Le profil de types est celui de GNU macOS ARM64 sur les deux ISA, explicitement documenté ; le long double étendu GNU x86_64 n’est pas implémenté.

Aucune modification de NovaFS, de l’ABI hors proposition conservée, d’Ethernet, de NovaAuth R2 ou du démarrage physique n’est autorisée pour contourner ces réserves. A8 physique reste fermé.

## Porte d’intégration

La MOE doit décider du lot partagé et du fournisseur du lancement ordinaire avant une fusion qui en dépend. Les résultats IPC à 384 Mio et 4 Gio, ainsi que les consultations documentaires, restent distincts des tests des vrais ELF OD. Les profils mémoire 16/32/64/128 Gio, le coût IPC avant/après et les scénarios physiques ne sont pas qualifiés par les dix mesures macOS. Toute régression connue du système partagé bloque la fusion.

Conserver la branche, le worktree et les preuves tant que cette décision ou une dépendance reste ouverte. Après intégration effectivement validée, vérifier ascendance, SHA distant, fichiers suivis/non suivis/ignorés, processus et consommateurs, puis retirer le seul worktree OD sans forçage. La suppression de la branche exige le contrôle séparé de son intégration ; aucune suppression anticipée n’est effectuée.

Le contrôle du noyau exact de main `e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9` est terminé sur AArch64 et x86_64 : témoin P9 réussi, mais `od --version`, `od -An -tx1 -N1 /documents/exemple.txt` et `/od --version` rendent 127. Les fichiers ELF et paquets sont présents dans le volume. Aucune exécution OD sur main n’est revendiquée. Le dossier `od-main-1796668033853505000` conserve sources, paramètres, empreintes et journaux. Le scénario de laboratoire à douze ouvertures conserve également une [expiration de bail](LIMITE-BAIL-LAB.md), distincte de ce blocage de résolution.
