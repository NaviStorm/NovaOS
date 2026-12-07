# Durées et retraits · Timing and unmaps

[Mesures brutes par démarrage / Per-boot readings](qualification.json) · [Sonde](../../../kernel/src/memory/temps_passif.rs) · [Chemin MMIO](../../../kernel/src/memory/mmio_passif.rs) · [Test du lot / Batch test](../../../boot/preparation-a8/parcours_natif_tests.rs)

Le délai d'environ 42 s sur le Dynabook est une observation de la MOA sur l'ancienne image. Aucune ventilation historique ne permet de lui attribuer une cause unique. Sur le BSP x86, les lectures TSC encadrées par LFENCE utilisent la fréquence du calibrage local. Les nombres sont des microsecondes entières cumulées et un nombre d'appels. Mesures inclusives, parfois imbriquées et sur des intervalles distincts. **Ne pas additionner les lignes.** Une interruption ou une suspension de VM peut allonger les mesures. Débordement ou fréquence manquante donnent « ? ». Aucun chronométrage ne décide d'une admission. Les temps apparaissent dans la synthèse STANDARD et le pied QR, hors contenu haché du rapport.

The owner observed roughly 42 seconds on Dynabook with the previous image. There is no historical breakdown to identify a unique cause. Fenced BSP TSC samples use local calibration. Counters report cumulative whole microseconds and call counts. Intervals can overlap, nest or cover different scopes. **Do not sum them.** Interrupts and VM scheduling may inflate samples. Overflow or missing frequency yields “?”. Timings never determine admission. STANDARD and the QR footer display timing outside the hashed report.

| Champ / Field | Périmètre / Scope | Q35 STANDARD µs | Appels / calls |
|---|---|---:|---:|
| PCI | Recensement ECAM natif / native ECAM inventory | 75 145 | 1 |
| MMIO | Tentative d'attribution par DRHD / per-engine attribution attempt | 130 | 1 |
| excl | Vérification des exclusions de page / page exclusions | 976 | 738 |
| VTd | Lecture effective de registres / actual register reads | 0 | 0 |
| alias | Contrôle des alias de mapping CPU / CPU mapping alias checks | 227 305 | 738 |
| pose | Installation et contrôle du mapping / install and verify mapping | 2 485 | 738 |
| retrait | Dépose et vérification de l'absence / unmap and verify absence | 2 580 | 738 |

Le Q35 passif refuse faute de décodeur indépendant. Le zéro VTd est une absence de sonde. Les contrôles d'alias portent aussi sur les relectures hors recensement initial. Ils dominent les sous-opérations de mapping observées ici. Le balayage des alias reste systématique. Aucun cache persistant de titres ou de traductions. Le temps de rendu couvre l'effacement, l'encodage et le dessin de la planche, hors libellé final, acquisition photographique et décodage macOS. Sur le démarrage QR, 7 677 → 1 970 octets, deux symboles, Zstd 18 108 µs et rendu 42 195 µs. Sur le démarrage brut distinct, cinq symboles, zéro compression et rendu 119 637 µs. Ce ne sont pas des performances matérielles.

Passive Q35 lacks an independent decoder, so no VT-d probe ran. Alias checks include later reads outside initial enumeration. They dominate the measured mapping steps here and remain mandatory. No persistent title or translation cache. Rendering covers clearing, encoding and drawing the sheet, excluding final caption, photography and host decoding. The compressed boot used two symbols (7,677 to 1,970 bytes, 18,108 µs compression, 42,195 µs rendering). A separate raw boot used five symbols, no compression and 119,637 µs rendering. These are virtual observations.

## Suppression d'une répétition · Removing redundant work

Chaque attribution relisait les mêmes décodeurs en fin d'unité et au début de la suivante. Dans un seul lot natif séquentiel, la relecture complète de fin fournit la borne initiale de l'unité suivante si la précédente a réussi et si le compteur de retraits n'a pas changé ni saturé. Le pont et le jeu de décodeurs appartiennent au même appel. Aucun mapping conservé. Un échec casse la réutilisation. Les vérifications par page, le contrôle DRAM, les titres, les lectures stables, la borne finale et le retrait RO/NX/UC restent obligatoires. Une dérive globale détectée ou un retrait incertain invalide aussi les succès du lot. Un changement transitoire revenu à la même valeur entre échantillons ne peut être exclu. Cette optimisation ne confère aucune preuve de propriété continue.

Previously each engine ended with the same decoder census that the next one started with. In a sequential native batch the complete final check bounds the next engine only after success and with an unchanged, unsaturated removal count. Bridge and decoders belong to the same call. No mapping survives. Failure breaks reuse. Page checks, DRAM verification, titles, stable reads, closing census and RO/NX/UC removal remain mandatory. Detected global drift or an uncertain removal invalidates earlier successes as well. Transient changes between equal samples cannot be ruled out. Continuous ownership is not established.

| Fixture synthétique / Synthetic fixture | Séparés / Separate | Groupés / Batched | Retraits évités / Saved |
|---|---:|---:|---:|
| 2 DRHD | 1 042 | 783 | 259 (24,9 %) |
| 4 DRHD | 2 100 | 1 317 | 783 (37,3 %) |

Même décision dans les deux calculs. Le test déplace aussi un décodeur en cours de lot et exige l'invalidation. Comparaison limitée à l'attribution dans les fixtures, sans extrapolation aux 11 384 retraits de tout l'ancien diagnostic. Relever les temps lors des prochains démarrages ordinaires uniquement.

Decisions agree in both calculations. The test also moves a decoder during the batch and requires invalidation. These fixture counts cover attribution alone. Do not extrapolate to the previous whole diagnostic's 11,384 removals. Read actual times during the next ordinary boots only.
