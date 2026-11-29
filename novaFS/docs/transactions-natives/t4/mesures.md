# Coût de la récupération locale · Local recovery costs

Sur un créneau exclusif, le banc ouvre en lecture seule un fichier ordinaire de 384 blocs de 4 Kio (1,5 Mio). Chaque cellule comporte quatre échauffements exclus puis 128 observations. Les percentiles utilisent le rang supérieur. Le temps mur et le temps CPU du thread couvrent le montage ou le parcours complet des deux graphes, y compris la destruction des structures temporaires. L’ouverture du fichier et la construction du périphérique sont hors chronométrage. Le tas mesure le maximum temporaire au-dessus du niveau initial de l’allocateur instrumenté. Les lectures sont des appels au périphérique de 4 Kio. Le cache de fichiers Darwin est chaud. Toute écriture ou FLUSH fait échouer le test.

Exclusive host slot, ordinary read-only file, 384 × 4 KiB blocks (1.5 MiB). Four excluded warmups and 128 observations per cell. Percentiles use nearest rank. Wall and thread CPU time cover mount or the full two-graph check, including temporary destruction. File open and device construction are outside the timer. Heap reports peak additional live bytes from the instrumented allocator. Reads count 4 KiB block requests. The Darwin file cache is warm. Any write or FLUSH fails the test.

| Hôte / Host | Secteur B | Vue / View | Opération | Mur p50 µs | Mur p95 µs | Mur p99 µs | CPU p50 µs | CPU p99 µs | Tas max B | Lectures max |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| aarch64 | 512 | old | mount | 262.04 | 286.79 | 311.79 | 262.17 | 308.21 | 36224 | 18 |
| aarch64 | 512 | old | check_pair | 1311.54 | 1403.88 | 1445.29 | 1311.58 | 1440.08 | 2400 | 143 |
| aarch64 | 512 | new | mount | 265.54 | 287.83 | 305.46 | 265.71 | 305.71 | 36224 | 18 |
| aarch64 | 512 | new | check_pair | 1367.12 | 1468.42 | 1487.88 | 1367.29 | 1481.71 | 2400 | 148 |
| aarch64 | 512 | RecoveryRequired | mount | 8.17 | 8.29 | 13.33 | 8.25 | 13.46 | 0 | 1 |
| aarch64 | 512 | RecoveryRequired | check_pair | 346.17 | 371.50 | 378.17 | 346.33 | 376.88 | 2128 | 38 |
| aarch64 | 4096 | old | mount | 262.12 | 281.54 | 299.62 | 262.29 | 299.79 | 36224 | 18 |
| aarch64 | 4096 | old | check_pair | 1312.21 | 1401.83 | 1446.79 | 1312.33 | 1434.25 | 2400 | 143 |
| aarch64 | 4096 | new | mount | 270.58 | 304.33 | 323.46 | 270.75 | 319.00 | 36224 | 18 |
| aarch64 | 4096 | new | check_pair | 1373.62 | 1455.38 | 1505.83 | 1369.54 | 1486.96 | 2400 | 148 |
| aarch64 | 4096 | RecoveryRequired | mount | 8.12 | 8.33 | 10.38 | 8.25 | 10.50 | 0 | 1 |
| aarch64 | 4096 | RecoveryRequired | check_pair | 350.50 | 371.83 | 435.00 | 350.67 | 429.17 | 2128 | 38 |
| x86_64 | 512 | old | mount | 395.88 | 418.12 | 435.00 | 397.00 | 437.00 | 36160 | 18 |
| x86_64 | 512 | old | check_pair | 2023.33 | 2146.00 | 2203.17 | 2024.00 | 2193.00 | 2336 | 143 |
| x86_64 | 512 | new | mount | 402.42 | 418.50 | 436.75 | 404.00 | 436.00 | 36160 | 18 |
| x86_64 | 512 | new | check_pair | 2099.88 | 2151.17 | 2182.00 | 2101.00 | 2180.00 | 2336 | 148 |
| x86_64 | 512 | RecoveryRequired | mount | 12.58 | 12.92 | 14.21 | 13.00 | 15.00 | 0 | 1 |
| x86_64 | 512 | RecoveryRequired | check_pair | 533.12 | 547.21 | 561.00 | 534.00 | 562.00 | 2064 | 38 |
| x86_64 | 4096 | old | mount | 394.08 | 415.54 | 457.54 | 395.00 | 454.00 | 36160 | 18 |
| x86_64 | 4096 | old | check_pair | 2021.46 | 2110.42 | 2140.88 | 2022.00 | 2132.00 | 2336 | 143 |
| x86_64 | 4096 | new | mount | 403.42 | 420.25 | 433.71 | 405.00 | 438.00 | 36160 | 18 |
| x86_64 | 4096 | new | check_pair | 2105.21 | 2210.21 | 2227.42 | 2106.00 | 2225.00 | 2336 | 148 |
| x86_64 | 4096 | RecoveryRequired | mount | 12.54 | 15.12 | 15.83 | 13.00 | 17.00 | 0 | 1 |
| x86_64 | 4096 | RecoveryRequired | check_pair | 533.25 | 555.54 | 587.67 | 534.00 | 588.00 | 2064 | 38 |

Les profils couvrent deux secteurs, trois images et deux opérations sur deux ISA, soit 3 072 mesures. Le montage de l’échantillon déchiré refuse dès la première lecture. Le contrôleur indépendant lit encore le graphe exploitable pour produire son rapport. L’horloge du thread est calibrée sous charge et pendant une pause. Darwin ARM64 utilise clock_gettime_nsec_np, Rosetta x86_64 utilise Mach THREAD_BASIC_INFO. Les échantillons, calibrages et compteurs de ressources figurent dans l’archive. Ces temps décrivent les copies du banc, hors délai de redémarrage, IPC et matériel physique.

Across both ISAs, two sector sizes, three images and two operations give 3,072 measured samples. Mount rejects this torn-anchor fixture on its first read. The independent checker continues inspecting the readable graph for diagnostics. Thread clocks are calibrated under load and across sleep. Native ARM64 uses clock_gettime_nsec_np, Rosetta uses Mach THREAD_BASIC_INFO. The archive contains every sample, clock calibration and resource monitor. These timings describe the host fixtures and exclude guest reboot, IPC and physical devices.

[Archive des mesures / Raw samples](evidence/qualification-t4.zip) · [Méthode / Method](../../../../novaOS/tests/novafs_t4/measure.py) · [Reproduction](reproduction.md)
