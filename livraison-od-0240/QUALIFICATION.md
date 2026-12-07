# OD — rapport de qualification

Le binaire Darwin et le laboratoire natif historique sont qualifiés dans le périmètre décrit. L’intégration ordinaire est bloquée par l’admission signée et la résolution des programmes dans main. La proposition IPC partagée n’est pas approuvée.

Révision du relevé / report revision : `c8957b28f972aff5108b7544dae7166aa8c51ea6`. Mach-O SHA-256 : `ab7a5a4b7f9882cc1efc18fd3b0a00374edff2a8ea40689ee7e7357541c64b55`.
Les empreintes des preuves, les relevés de construction et les identités natives sont reliés dans [qualification-finale.json](qualification-finale.json). Les résultats gardent leur révision originale et l’état local des sources ; la réutilisation repose sur les empreintes des binaires.

| Suite | Plateforme | Exécutés | Réussis | Écarts stricts |
|---|---|---:|---:|---:|
| Différentiel GNU | Darwin ARM64 | 1621 | 1621 | 0 |
| Options et locales | Darwin ARM64 | 114 | 114 | 0 |
| E/S générales | Darwin ARM64 | 114 | 113 | 1 |
| Descripteurs hérités | Darwin ARM64 | 86 | 84 | 2 |
| Lectures injectées | Darwin ARM64 | 3 | 3 | 0 |
| Fermetures injectées | Darwin ARM64 | 6 | 6 | 0 |
| SIGPIPE hérité | Darwin ARM64 | 3 | 3 | 0 |
| QEMU formats | aarch64/P9-512 | 110 | 110 | 0 |
| QEMU formats | aarch64/P9-4096 | 110 | 110 | 0 |
| QEMU formats | x86_64/P9-512 | 110 | 110 | 0 |
| QEMU formats | x86_64/P9-4096 | 110 | 110 | 0 |
| QEMU pipes | aarch64/P9-512 | 7 | 7 | 0 |
| QEMU pipes | aarch64/P9-4096 | 7 | 7 | 0 |
| QEMU pipes | x86_64/P9-512 | 7 | 7 | 0 |
| QEMU pipes | x86_64/P9-4096 | 7 | 7 | 0 |
| Documentation native | aarch64/P9-4096 | 9 | 9 | 0 |
| Documentation native | aarch64/P9-512 | 9 | 9 | 0 |
| Documentation native | x86_64/P9-4096 | 9 | 9 | 0 |
| Documentation native | x86_64/P9-512 | 9 | 9 | 0 |

Chaque profil natif de 110 cas comprend 109 comparaisons GNU et un contrôle de l’identité de version Nova. AArch64/P9-4096 réunit 106 cas avant la pause demandée et quatre cas sur un nouveau démarrage ; le démarrage interrompu n’est pas reclassé en arrêt normal. Les trois autres profils de formats enregistrent l’arrêt SMP normal. Les sept cas de pipes supplémentaires par profil utilisent 216, 324 et 1 296 octets, au-delà de la frontière de 128 octets.

Les trois écarts stricts après erreur de lecture restent des échecs de comparaison, avec assertions indépendantes de sûreté Nova réussies. GNU 9.12 peut afficher des données non initialisées après une erreur de lecture suivie d’un fichier valide. Son défaut de non-progression -S0/-N1 possède un témoin borné distinct. Aucun de ces comportements n’est reproduit. Voir [DIVERGENCE-LECTURE.md](DIVERGENCE-LECTURE.md).

Le scénario distinct de douze ouvertures reste en échec (statut shell 5 après expiration du bail, processus OD à 0). Le flux de 1 296 octets depuis un fichier unique garde les mêmes octets et droits, mais ne qualifie pas ce scénario à douze ouvertures. Voir [LIMITE-BAIL-LAB.md](LIMITE-BAIL-LAB.md).

## Main exact sans la proposition IPC

Les deux architectures démarrent le commit main publié exact, sans correctif des sources. Le témoin de lecture P9 ordinaire réussit. OD et son paquet signé sont présents, mais nsh ordinaire ne résout ni OD ni /od : aucune exécution de l’ELF OD sur main n’est revendiquée. Le blocage concerne l’admission et la route de lancement, et non la lecture partielle des pipes.

- `aarch64` : `e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9` ; `od-main-1796668033853505000/aarch64/results.json`.
- `x86_64` : `e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9` ; `od-main-1796668033853505000/x86_64/results.json`.

L’ELF actuel utilise IPC_RECEIVE historique et s’exécute sur le noyau de laboratoire historique sans IPC_PIPE_READ. Un courtier Ring 3 persistant reste une autre solution architecturale ; la nécessité absolue d’une extension noyau n’est pas démontrée. Voir [LOT-PARTAGE.md](LOT-PARTAGE.md), le [diff exact des cinq fichiers noyau](diff-noyau-partage.patch) et l’[inventaire des 40 fichiers](INVENTAIRE-PARTAGE.md).

## Performances et limites restantes

Les dix charges Darwin respectent individuellement Nova/GNU ≤ 1,10. [Tableaux issus des mesures brutes, dispersion et méthode](PERFORMANCES.md). Aucun temps QEMU n’est comparé au temps GNU natif.

Les limites natives restent explicites : 32 arguments UTF-8/2 560 octets ; classification ASCII ; absence de transmission de locale et de POSIXLY_CORRECT par le lanceur historique ; consommation de stdin par trames entières ; absence de lecteur POSIX partagé et de signal SIGPIPE natif ; profil numérique GNU macOS ARM64 sur les deux ISA. Le long double étendu x86 n’est pas simulé. Voir [PROFIL-NATIF.md](PROFIL-NATIF.md).

Les preuves du lot partagé sont distinctes : 29 contrôles hôte, 18 groupes IPC par architecture à 384 Mio et 4 Gio, et les 36 consultations documentaires ci-dessus avec zéro écriture P9. Le contrôle mémoire conserve la restitution exacte et la détection des fuites. Les profils 16/32/64/128 Gio, le coût IPC avant/après et les démarrages physiques ne sont pas qualifiés ici. A8 reste fermé. Aucune fusion main, modification Ethernet, reprise NovaAuth R2 ou migration Foundation n’est effectuée.
