# Bilan de couverture du catalogue

Base Git `8692d831c578fd2678ff945166eecee065e5027a`.

**9 257 → 1 521 083 identifiants**. 4 737 688 observations dont 22 379 observations historiques conservées.

Le décompte porte sur les identifiants du catalogue. Plusieurs projections peuvent décrire la même opération.

| Famille | Avant | Ajouts distincts | Après | Nouvelles observations |
|---|---:|---:|---:|---:|
| Apple | 366 | 703 354 | 703 720 | 3 606 371 |
| Microsoft | 3 683 | 435 557 | 439 240 | 435 557 |
| Linux | 136 | 134 532 | 134 668 | 218 032 |
| GNU glibc | 911 | 17 295 | 18 206 | 156 445 |
| musl | 0 | 10 218 | 10 218 | 20 433 |
| POSIX | 1 231 | 1 442 | 2 673 | 3 678 |
| Khronos | 1 765 | 30 264 | 32 029 | 45 164 |
| Qt | 245 | 108 176 | 108 421 | 108 176 |
| GTK / GIR | 0 | 42 135 | 42 135 | 63 748 |
| SQLite / libuv / OpenSSL | 0 | 28 853 | 28 853 | 57 705 |
| NovaOS | 479 | 0 | 479 | 0 |
| Node.js / ONNX | 441 | 0 | 441 | 0 |

## Portée mesurée

Les dénominateurs portent sur les entrées des sources verrouillées, les en-têtes effectivement proposés au compilateur et les projections disponibles dans chaque SDK. Les tableaux interactifs détaillent les variantes, les refus et les éditions. Un taux global pour toutes les API publiques des plateformes reste indéterminé.

| Collecte | Profils | Observations | En-têtes acceptés / refusés | Modules indisponibles ou exclus |
|---|---:|---:|---:|---:|
| apple-arm64-14.5 | 217 | 341 810 | — | 39 |
| apple-arm64-15.2 | 226 | 376 362 | — | 43 |
| apple-arm64-26.5 | 246 | 428 351 | — | 53 |
| apple-arm64 | 263 | 463 633 | — | 70 |
| apple-c-arm64 | 234 | 196 820 | 5 370 / 36 | 0 |
| apple-c-x86_64 | 234 | 195 421 | 5 370 / 36 | 0 |
| apple-x86_64-14.5 | 217 | 342 204 | — | 39 |
| apple-x86_64-15.2 | 226 | 374 874 | — | 43 |
| apple-x86_64-26.5 | 246 | 426 869 | — | 53 |
| apple-x86_64 | 263 | 460 027 | — | 70 |
| debian-glibc | 36 | 23 294 | 481 / 8 | 0 |
| debian-linux | 22 | 161 434 | 1 931 / 25 | 0 |
| gir | 34 | 37 186 | — | 0 |
| glibc | 433 | 133 151 | — | 0 |
| gtk4 | 10 | 26 562 | — | 0 |
| khronos | 7 | 45 164 | — | 0 |
| linux | 82 | 56 598 | — | 0 |
| musl | 320 | 20 433 | 366 / 0 | 0 |
| posix | 9 | 3 678 | — | 0 |
| qt-meta | 157 | 9 317 | — | 25 |
| qt-qml | 104 | 18 365 | — | 15 |
| qt | 162 | 80 494 | 1 690 / 0 | 0 |
| server-libraries | 6 | 57 705 | 308 / 8 | 0 |
| windows | 674 | 435 557 | — | 0 |

## Lacunes

- POSIX 2024 : les clauses, options, macros XBD et utilitaires XCU demandent un rapprochement avec une copie normative complète autorisée. Les pages bibliographiques historiques et les index ne démontrent pas la couverture de ces contrats.
- Les projections Clang, Swift et CLI laissent ouvertes la disponibilité effective, la documentation indépendante de chaque symbole, les autres profils de compilation et les API publiées uniquement dans les manuels ou les en-têtes absents des métadonnées.
- Qt couvre les en-têtes publics agrégés, les méta-objets rapprochés et les exports QML déclarés. Les comportements dynamiques dépourvus de métadonnées demandent une autre source. Les GIR couvrent les namespaces distribués dans les entrées. Les autres bibliothèques, SDK et versions restent à inventorier.
- Les descriptions fonctionnelles, erreurs, exemples, dates et équivalents natifs sont affichés lorsqu’une source les justifie. Les adaptations NovaOS et les tests de conformité des bibliothèques demeurent distincts de cet inventaire.

[HTML](../reference/catalogue.fr.html) · [Couverture](../reference/couverture.fr.html) · [JSON](integral/measurement.json) · [Méthode](inventaire-integral.fr.md)
