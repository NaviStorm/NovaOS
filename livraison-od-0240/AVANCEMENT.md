# OD — développement en cours, incomplet

Le Mach-O ARM64 est construit par `sh livraison-od-0240/build-od.sh` et se
trouve dans `build/od-cargo/release/od`. Dépendance dynamique : libSystem
Darwin ; Rust std et alloc sont liés au binaire. Aucune crate tierce pour la cible hôte ; dépendances natives détaillées dans DEPENDANCES.md.
Le moteur, le parseur et la conversion flottante autonome sont originaux MIT ; les interfaces Darwin sont dans host.rs et platform.rs.
Les tailles de long et long double sont pour l’instant celles de macOS ARM64.
Ne pas transposer ces tailles silencieusement au profil x86_64.

Le dernier banc exécuté comprend 1 282 comparaisons exactes avec GNU,
avec graine 2700240. Il couvre les formats entiers, caractères, flottants
IEEE demi/simple/double et bfloat16, formats combinés, endian, largeurs,
chaînes, offsets historiques et plusieurs erreurs. Dernier passage : 1 282/1 282, dans build/od-tests-1795280023466521000/results.json, après 855d1be (sources non commitées).
Les 32 contrôles E/S, locales et documentation réussissent également :
build/od-io-1795280030390494000/results.json. Ce nombre ne prouve pas l’exhaustivité.
Les preuves locales sont dans des répertoires build/od-tests horodatés ;
les anciennes divergences sont conservées.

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
- Étendre les E/S fautives et les très grands flux ; locales, fichiers refusés,
  SIGPIPE, limite de fichier et stdin partagé ont réussi.
- Mode chaînes : mémoire proportionnelle à la chaîne candidate (comme GNU) ; vérifier les erreurs d’allocation.
- Manuel ARC-026, validation complète de --help/--version et absence de droits métier.
- Revalidation du parseur, moteur et convertisseur no_std partagés : implémentés.
- Deux ELF courants reconstruits et leurs sources/empreintes vérifiées.
- QEMU P9/512 et P9/4096 sur les deux ISA, lancement nsh : non exécutés.
  L’autorité fictive a été retrouvée et sa clé publique vérifiée ; le banc
  prépare des paquets OD nouvellement signés et des copies des seules images fictives.
- Archives, manifestes après extraction et publication.

La limite du transport natif relevée dans README.md demeure une réserve
d’intégration. Elle ne bloque pas les développements macOS. Aucune modification
partagée, aucun push et aucune qualification NovaOS revendiquée.
