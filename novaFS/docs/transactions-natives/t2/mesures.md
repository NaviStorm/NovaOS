# Mesures sur fichiers Darwin / Darwin file measurements

Chaque cellule comporte quatre échauffements puis 64 publications. Une écriture utile porte sur 4 096 octets par fichier, au même offset. Après chaque publication, deux plans disjoints partent de la même tête et un seul gagne. Le chronomètre couvre la préparation et la publication jusqu’à la réponse de F2. Les appels de l’arbitre IPC et le parcours invité sont hors de ce banc. / Each cell uses four warm-ups and 64 samples, overwriting 4,096 bytes per file at the same offset. After each publication two disjoint plans start at the same head and one wins. Timing includes preparation and publication through the F2 response. The harness does not exercise guest services or IPC.

Les séries utilisent le même Mac ARM64, avec Darwin natif ou Rosetta. Les processus de mesure T2 sont séquentiels. La charge de l’hôte et la durabilité après perte d’alimentation physique ne sont pas contrôlées. Les secteurs sont la géométrie logique du fichier jetable. Chaque commande bloc porte sur 4 Kio. Le backend attend le résultat de `sync_all` à chaque barrière. / Both ISA profiles run on one ARM64 Mac. T2 benchmark processes run sequentially. Host load and survival of a physical power loss are uncontrolled. Sector size describes the disposable file’s logical geometry. Every block operation transfers 4 KiB. The backend waits for `sync_all` on each barrier.

## Cache par défaut / Default read cache

| ISA | Secteur B | Fichiers × 4 Kio | Préparation p50 / p99 ms | Publication p50 / p99 ms | Débit utile MiB/s | Lectures p50 | Écritures p50 | FLUSH |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| aarch64 | 512 | 1 | 0.520 / 1.395 | 8.076 / 8.361 | 0.460 | 4 | 6 | 2 |
| aarch64 | 512 | 2 | 0.870 / 1.559 | 7.936 / 16.758 | 0.866 | 6 | 7 | 2 |
| aarch64 | 512 | 4 | 1.611 / 3.322 | 7.905 / 10.380 | 1.609 | 10 | 9 | 2 |
| aarch64 | 4096 | 1 | 0.315 / 1.061 | 8.277 / 9.278 | 0.456 | 4 | 6 | 2 |
| aarch64 | 4096 | 2 | 0.230 / 0.373 | 8.425 / 150.243 | 0.584 | 6 | 7 | 2 |
| aarch64 | 4096 | 4 | 2.458 / 2.799 | 9.142 / 11.222 | 1.405 | 10 | 9 | 2 |
| x86_64 | 512 | 1 | 0.505 / 1.080 | 8.408 / 10.228 | 0.435 | 4 | 6 | 2 |
| x86_64 | 512 | 2 | 1.304 / 2.839 | 8.178 / 9.331 | 0.818 | 6 | 7 | 2 |
| x86_64 | 512 | 4 | 2.908 / 4.378 | 8.213 / 9.981 | 1.386 | 10 | 9 | 2 |
| x86_64 | 4096 | 1 | 0.881 / 1.446 | 8.654 / 222.317 | 0.238 | 4 | 6 | 2 |
| x86_64 | 4096 | 2 | 1.242 / 2.508 | 5.821 / 8.387 | 1.094 | 6 | 7 | 2 |
| x86_64 | 4096 | 4 | 2.437 / 4.143 | 6.500 / 9.118 | 1.742 | 10 | 9 | 2 |

Le débit divise les octets utiles cumulés par la somme des durées de préparation et publication. Les créations initiales, le test de conflit intercalé et la construction du tableau d’opérations sont exclus. Le p50 est la médiane, le p99 est le 64e ordre sur 64 valeurs. Ce dernier décrit le maximum de cette petite série. / Throughput divides all payload bytes by the sum of preparation and publication times. Setup, the separate conflict scenario and caller-side operation construction are excluded. The p50 is the median. The nearest-rank p99 is the maximum of 64 samples.

## Coût du plan / Plan cost

| ISA | Secteur B | Fichiers | Tas retenu p50 B | Pic supplémentaire maximal B | Blocs données / métadonnées p50 | Préparation rejetée p50 µs | Refus p50 µs |
|---|---:|---:|---:|---:|---:|---:|---:|
| aarch64 | 512 | 1 | 21088 | 21184 | 1 / 4 | 212.3 | 9.4 |
| aarch64 | 512 | 2 | 25184 | 25280 | 2 / 4 | 486.9 | 14.7 |
| aarch64 | 512 | 4 | 33312 | 33472 | 4 / 4 | 439.1 | 16.5 |
| aarch64 | 4096 | 1 | 21088 | 21184 | 1 / 4 | 288.2 | 20.9 |
| aarch64 | 4096 | 2 | 25184 | 25280 | 2 / 4 | 343.0 | 9.4 |
| aarch64 | 4096 | 4 | 33312 | 33472 | 4 / 4 | 143.2 | 6.3 |
| x86_64 | 512 | 1 | 21040 | 21168 | 1 / 4 | 525.4 | 15.7 |
| x86_64 | 512 | 2 | 25168 | 25280 | 2 / 4 | 914.4 | 17.8 |
| x86_64 | 512 | 4 | 33312 | 33456 | 4 / 4 | 828.1 | 17.7 |
| x86_64 | 4096 | 1 | 21040 | 21168 | 1 / 4 | 574.2 | 17.9 |
| x86_64 | 4096 | 2 | 25168 | 25280 | 2 / 4 | 1069.4 | 18.4 |
| x86_64 | 4096 | 4 | 33312 | 33456 | 4 / 4 | 818.1 | 14.3 |

Cette seconde table désactive le cache de pages propres pour isoler les allocations du plan. Le compteur utilise la capacité réelle des allocations Darwin, hors pile, entrée de l’appelant et mémoire du cache de fichiers hôte. Le descripteur `Batch` occupe 640 octets et `BatchWriter` 16 octets en ligne sur les deux ISA. La colonne de pic inclut les temporaires de préparation. Pour chaque profil sans cache, 64 préparations suivies d’abandon restituent exactement le niveau initial du tas. / With clean-page caching disabled, this table isolates plan allocations. The allocator meter uses actual Darwin allocation capacities and excludes stack, caller input and host filesystem caches. Inline sizes are 640 bytes for `Batch` and 16 for `BatchWriter` on both ISAs. Peak includes preparation temporaries. In every cache-disabled group, 64 prepare/abort cycles returned the heap to its exact starting level.

Pour les trois tailles, le coût compté est celui des pages de données, des métadonnées et d’une écriture supplémentaire d’ancre. La préparation émet zéro écriture et zéro FLUSH. Le commit mutateur émet exactement deux FLUSH. Les 64 tentatives disjointes perdantes de chaque cellule sont refusées sans E/S supplémentaire à la comparaison de tête. Le coût de leur préparation déjà effectuée figure séparément. / Counts cover data, metadata and one extra anchor write. Preparation issues zero writes and zero flushes. Each mutating commit issues exactly two flushes. All 64 losing disjoint plans per cell are refused without additional device I/O during head comparison. Their already-spent preparation time is reported separately.

[Échantillons ARM64 / ARM64 samples](evidence/measure-aarch64.json) · [Rosetta samples](evidence/measure-x86_64.json) · [Colonnes et p99 ARM64 / ARM64 percentiles](evidence/summary-aarch64.json) · [x86_64 percentiles](evidence/summary-x86_64.json) · [Banc / Benchmark](../../../lab/transactions_t2/measure.rs)
