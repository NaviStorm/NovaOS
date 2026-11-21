# OD — développement en cours, incomplet

Le Mach-O ARM64 est construit par `sh livraison-od-0240/build-od.sh` et se
trouve dans `build/od-cargo/release/od`. Dépendance dynamique : libSystem
Darwin ; Rust std et alloc sont liés au binaire. Aucune crate tierce ajoutée.
Le moteur est original MIT ; les routines Darwin sont dans platform.rs.
Les tailles de long et long double sont pour l’instant celles de macOS ARM64.
Ne pas transposer ces tailles silencieusement au profil x86_64.

Le banc `tests-options-od.sh` comprend 900 comparaisons exactes avec GNU,
avec graine 2700240. Il couvre les formats entiers, caractères, flottants
IEEE demi/simple/double et bfloat16, formats combinés, endian, largeurs,
chaînes, offsets historiques et plusieurs erreurs. Dernier passage avant
séparation de platform.rs : 900/900. Ce nombre ne prouve pas l’exhaustivité.
Les preuves locales sont dans build/od-tests ; les anciennes divergences
restent présentes, même lorsqu’un nouveau results.json constate leur correction.

Corrections issues du différentiel : précision des sous-normaux, traitement
de fBz, répartition des espaces entre formats, adresse des chaînes vides,
rejet de f1/f16 et de -w0, argument obligatoire de -S (forme courte).

Première campagne performance sous verrou, cinq mesures alternées, C :

| Octets | Traitement | Nova médiane s | GNU médiane s | Ratio | Verdict |
|---:|---|---:|---:|---:|---|
| 128 | x1 | 0,004747 | 0,004537 | 1,046 | seuil respecté |
| 1048576 | x1 | 0,046748 | 0,085168 | 0,549 | seuil respecté |
| 1048576 | fD | 0,165315 | 0,139193 | 1,188 | échec |
| 1048576 | o2, -v | 0,032267 | 0,050276 | 0,642 | seuil respecté |

Mesures brutes et journaux `/usr/bin/time -l` : build/od-benchmark.
Après réduction des allocations flottantes, le rejeu a été refusé à cause
de la charge externe. Les résultats ci-dessus ne qualifient pas le code
modifié. Corpus supplémentaires, dispersion/p95 et mesure soutenue restent
nécessaires. Le seuil global n’est pas atteint.

## Travaux non terminés

- Matrice exhaustive source/manuel/tests, diagnostics et précédences complexes.
- Tests des locales, E/S fautives, fichiers refusés, pipes et très grands flux.
- Mémoire bornée du mode chaînes pour une chaîne très longue, erreurs d’allocation.
- Manuel ARC-026, validation complète de --help/--version et absence de droits métier.
- Portage no_std de l’adaptateur et du parseur ; conversions flottantes natives
  autonomes (le moteur reçoit des fonctions de conversion et de classification).
- Deux ELF, QEMU P9/512 et P9/4096, lancement nsh et preuves de qualification.
- Archives, manifestes après extraction et publication.

La limite du transport natif relevée dans README.md demeure une réserve
d’intégration. Elle ne bloque pas les développements macOS. Aucune modification
partagée, aucun push et aucune qualification NovaOS revendiquée.
