# Mesures du lot T3 · T3 measurements

Darwin ARM64 natif et x86_64 sous Rosetta. Fichier jetable, cache P9 désactivé, barrières par `sync_all`. Une seule série par cellule, quatre échauffements et 128 observations retenues. Chaque paire donne p50 / p99 au rang supérieur. X écrit 48 octets sur chacun de deux fichiers. S réserve deux fichiers puis abandonne. L’admission inclut ID_NEW, BEGIN, deux DECLARE et RESERVE. La colonne réservation isole RESERVE. Le CPU est celui du thread hôte sur le cycle complet.

Native Darwin ARM64 and x86_64 under Rosetta, disposable host file, P9 cache disabled and two real persistence barriers on writes. Each cell has one series, four warm-ups and 128 retained samples. Pairs are nearest-rank p50 / p99. X writes 48 bytes to each of two files. S reserves both then aborts. Admission includes issuing the ID, BEGIN, two declarations and RESERVE. The reserve column times RESERVE alone. CPU covers the whole cycle on the host thread.

| ISA | Secteur / sector (B) | Mode | Admission (µs) | RESERVE (ns) | 2 WRITE + PREPARE (µs) | COMMIT (ms) | CPU (µs) | Conflit / conflict (ns) |
|---|---|---|---|---|---|---|---|---|
| aarch64 | 512 | S | 37.625 / 49.875 | 42.000 / 84.000 | — | — | 37.833 / 50.083 | — |
| aarch64 | 512 | X | 48.917 / 236.167 | 166.000 / 417.000 | 857.625 / 3723.667 | 8.535 / 9.681 | 1345.583 / 4953.375 | 542.000 / 1709.000 |
| aarch64 | 4096 | S | 37.250 / 102.250 | 42.000 / 125.000 | — | — | 37.417 / 102.917 | — |
| aarch64 | 4096 | X | 103.833 / 352.042 | 208.000 / 500.000 | 2014.541 / 3784.250 | 8.641 / 9.448 | 3091.875 / 5170.875 | 750.000 / 1625.000 |
| x86_64 | 512 | S | 57.458 / 101.708 | 83.000 / 334.000 | — | — | 58.000 / 81.000 | — |
| x86_64 | 512 | X | 78.000 / 282.375 | 375.000 / 3334.000 | 2550.583 / 3745.250 | 8.494 / 12.458 | 3446.000 / 5393.000 | 1250.000 / 3416.000 |
| x86_64 | 4096 | S | 62.625 / 285.584 | 84.000 / 667.000 | — | — | 63.000 / 289.000 | — |
| x86_64 | 4096 | X | 168.000 / 294.458 | 416.000 / 750.000 | 2923.583 / 3748.750 | 8.467 / 9.879 | 3702.000 / 5248.000 | 1416.000 / 13125.000 |

**Mémoire et E/S hôtes · Host heap and I/O.** Octets de tas demandés au-delà de la référence chaude, allocation du processus de test et du moteur incluse pendant le cycle. Le résident désigne le delta après RESERVE. Peak counts live allocator bytes over the warm baseline, including engine temporaries. I/O triples are 4 KiB reads, writes and FLUSH calls.

| ISA | Secteur / sector | Mode | Résident / held (B) | Pic / peak (B) | Préparation / staging R/W/F | COMMIT R/W/F |
|---|---|---|---|---|---|---|
| aarch64 | 512 | S | 288 | 736 | 0/0/0 | 0/0/0 |
| aarch64 | 512 | X | 288 | 27056 | 44/0/0 | 15/7/2 |
| aarch64 | 4096 | S | 288 | 736 | 0/0/0 | 0/0/0 |
| aarch64 | 4096 | X | 288 | 27056 | 44/0/0 | 15/7/2 |
| x86_64 | 512 | S | 288 | 720 | 0/0/0 | 0/0/0 |
| x86_64 | 512 | X | 288 | 27008 | 44/0/0 | 15/7/2 |
| x86_64 | 4096 | S | 288 | 720 | 0/0/0 | 0/0/0 |
| x86_64 | 4096 | X | 288 | 27008 | 44/0/0 | 15/7/2 |

**Concurrence · Contention.** Seize titulaires déclarent X sur le même fichier. Le coût de vidange inclut QUERY, ABORT et ACK pour chacun. The single executor promoted 16 distinct holders in FIFO order. Drain time includes querying, aborting and collecting each ticket.

| ISA | Secteur / sector | 16 tickets (B) | Vidange / drain (µs) |
|---|---|---|---|
| aarch64 | 512 | 6400 | 4.459 |
| aarch64 | 4096 | 6400 | 9.625 |
| x86_64 | 512 | 6400 | 18.833 |
| x86_64 | 4096 | 6400 | 14.625 |

Dans les paires disjointes provoquées sur une tête commune, les 128 secondes publications par cellule X sont refusées sans E/S. Ce scénario mesure le coût d’un refus conservateur. La fréquence en production dépend des charges. Each induced pair has two disjoint writers with the same initial head. All 128 second commits per X cell are rejected without device I/O. Production conflict frequency remains unknown.

**IPC invités · Guest IPC.** Requêtes de la transaction du shell sur la paire fichier, y compris dix envois COMMIT et la réconciliation. Les opérations de mise en place, les autres clients et les messages de synchronisation du banc sont hors de ce compteur. The file count covers shell requests for the instrumented batch. Ten asynchronous COMMITs share one publication. The last column gives block reads, writes, FLUSH and block-service round trips during each actual COMMIT. A second entry belongs to a distinct client transaction. Guest functional timings are excluded from the exclusive host benchmarks.

| ISA | Secteur / sector | Scénario / scenario | Requêtes fichier / file requests | COMMIT R / W / FLUSH / IPC |
|---|---|---|---|---|
| aarch64 | 512 | nominal | 28 | 1 / 7 / 2 / 10 |
| aarch64 | 512 | prepare-death | 29 | 14 / 7 / 2 / 23 |
| aarch64 | 512 | publication-death | 37 | 3 / 6 / 2 / 11; 1 / 7 / 2 / 10 |
| aarch64 | 4096 | nominal | 28 | 1 / 7 / 2 / 10 |
| aarch64 | 4096 | prepare-death | 29 | 14 / 7 / 2 / 23 |
| aarch64 | 4096 | publication-death | 37 | 3 / 6 / 2 / 11; 1 / 7 / 2 / 10 |
| x86_64 | 512 | nominal | 27 | 1 / 7 / 2 / 10 |
| x86_64 | 512 | prepare-death | 29 | 14 / 7 / 2 / 23 |
| x86_64 | 512 | publication-death | 37 | 3 / 6 / 2 / 11; 1 / 7 / 2 / 10 |
| x86_64 | 4096 | nominal | 28 | 1 / 7 / 2 / 10 |
| x86_64 | 4096 | prepare-death | 29 | 14 / 7 / 2 / 23 |
| x86_64 | 4096 | publication-death | 37 | 3 / 6 / 2 / 11; 1 / 7 / 2 / 10 |

| ISA | Secteur / sector | Copies avant saturation / prior copies | FULL | rm | touch |
|---|---|---|---|---|---|
| aarch64 | 512 | 20 | 23 | 23 | 23 |
| aarch64 | 4096 | 20 | 23 | 0 | 0 |
| x86_64 | 512 | 20 | 23 | 0 | 0 |
| x86_64 | 4096 | 20 | 23 | 0 | 0 |

**Ressources du banc · Lab resources.** 23 démarrages, 0 avec autre VM détectée. Minimum disponible 331.90 Gio. Pic RSS échantillonné des processus QEMU 403.91 Mio. Each value covers the emulator process on the host. The archive records per-cell load, CPU and RSS peaks. The exclusive benchmark recorded zero external VMs.

La dernière sauvegarde invitée de référence de 4 Mio demandait 5 796 allers-retours IPC. La cible < 1 s et ≤ 64 reste ouverte pour T5/T6. The 4 MiB pre-stable target remains open. T3 times small transactions and does not replace the end-to-end IPC measurement. [Archive](evidence/qualification-t3.zip)
