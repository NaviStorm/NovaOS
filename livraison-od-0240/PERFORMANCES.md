# OD — performances macOS ARM64

SHA-256 Mach-O : `ab7a5a4b7f9882cc1efc18fd3b0a00374edff2a8ea40689ee7e7357541c64b55`.
Preuve / evidence : `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/od/od-benchmark-1796667867841865000`.

Cinq mesures appariées alternées après échauffement ; sorties exactes vérifiées avant chronométrage. Le démarrage sur 128 octets est la moyenne de 50 lancements directs par échantillon. CPU, RSS, débit, durées brutes et activité externe sont conservés.

| Taille / lignes | Traitement | Nova (s) | GNU (s) | Nova/GNU | ≤ 1,10 |
|---:|---|---:|---:|---:|---|
| 128 / 9 | -t x1, file | 0.002044197 | 0.001991403 | 1.026511 | OK |
| 1048576 / 65537 | -t x1, file | 0.046643083 | 0.082158292 | 0.567722 | OK |
| 1048576 / 65537 | -t fD, file | 0.046740542 | 0.131531000 | 0.355358 | OK |
| 1048576 / 65537 | -v -t o2, file | 0.032140583 | 0.047572209 | 0.675617 | OK |
| 1048576 / 65537 | -t c, file | 0.047789291 | 0.096286834 | 0.496322 | OK |
| 1048576 / 13107 | -S 3, file | 0.007002792 | 0.007325625 | 0.955931 | OK |
| 8388608 / 524289 | -t fD, file | 0.376934958 | 1.066073375 | 0.353573 | OK |
| 8388608 / 524289 | -t x1, file | 0.342695834 | 0.618739208 | 0.553862 | OK |
| 8388608 / 524289 | -t fD, pipe | 0.376626375 | 1.078900375 | 0.349084 | OK |
| 8388608 / 524289 | -t x1, pipe | 0.342414166 | 0.619383042 | 0.552831 | OK |

| Traitement | Nova min / max / p95 (s) | GNU min / max / p95 (s) |
|---|---|---|
| 128 -t x1 file | 0.002030365 / 0.002397651 / 0.002397651 | 0.001960958 / 0.002017317 / 0.002017317 |
| 1048576 -t x1 file | 0.045509834 / 0.048099000 / 0.048099000 | 0.081204583 / 0.086261708 / 0.086261708 |
| 1048576 -t fD file | 0.045526000 / 0.047134500 / 0.047134500 | 0.130403792 / 0.133149750 / 0.133149750 |
| 1048576 -v -t o2 file | 0.031444875 / 0.032371625 / 0.032371625 | 0.046697208 / 0.047998959 / 0.047998959 |
| 1048576 -t c file | 0.046770917 / 0.048542708 / 0.048542708 | 0.094430583 / 0.098446875 / 0.098446875 |
| 1048576 -S 3 file | 0.006994292 / 0.007083000 / 0.007083000 | 0.007015542 / 0.007352083 / 0.007352083 |
| 8388608 -t fD file | 0.374065583 / 0.378048208 / 0.378048208 | 1.063182333 / 1.118978375 / 1.118978375 |
| 8388608 -t x1 file | 0.340057000 / 0.345150667 / 0.345150667 | 0.617284833 / 0.621403708 / 0.621403708 |
| 8388608 -t fD pipe | 0.372139000 / 0.378737334 / 0.378737334 | 1.073972292 / 1.083576709 / 1.083576709 |
| 8388608 -t x1 pipe | 0.339727458 / 0.344035916 / 0.344035916 | 0.616233125 / 0.622456250 / 0.622456250 |

Avec cinq échantillons, p95 au rang supérieur est le maximum, sans estimation robuste de queue. Les dépassements historiques 1,188 et 1,100497 restent conservés. Ces temps Darwin ne mesurent ni QEMU, ni le coût de la proposition IPC.
