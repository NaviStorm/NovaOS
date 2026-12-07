# OD — historique des campagnes

Les sections ci-dessous conservent les observations historiques, y compris les dépassements et interruptions. Elles ne décrivent pas toutes l’état courant. La reprise utilise le commit `76ff8b9b7a0173c1b5347fec52d3deabfe6a9891`, puis les commits de restauration ; elle ne repart pas de `855d1be`.

La requalification macOS du mandat 73971 et ses mesures exactes figurent dans [PERFORMANCES.md](PERFORMANCES.md). Le [lot partagé](LOT-PARTAGE.md) est distinct et son intégration attend la MOE. Les anciens chemins `build/...` de ce journal sont historiques : les preuves restaurées se trouvent sous `OS-archives/od/reprise-20261207/build/`, et les nouvelles campagnes sous `OS-build/od/` avant archivage.

Le Mach-O ARM64 est construit par `sh livraison-od-0240/build-od.sh` et se
trouve dans `build/od-cargo/release/od`. Dépendance dynamique : libSystem
Darwin ; Rust std et alloc sont liés au binaire. Aucune crate tierce pour la cible hôte ; dépendances natives détaillées dans DEPENDANCES.md.
Le moteur, le parseur et la conversion flottante autonome sont originaux MIT ; les interfaces Darwin sont dans host.rs et platform.rs.
Les tailles de long et long double sont pour l’instant celles de macOS ARM64.
Ne pas transposer ces tailles silencieusement au profil x86_64.

Le premier banc historique décrit ici comprend 1 282 comparaisons exactes avec GNU,
avec graine 2700240. Il couvre les formats entiers, caractères, flottants
IEEE demi/simple/double et bfloat16, formats combinés, endian, largeurs,
chaînes, offsets historiques et plusieurs erreurs. Passage historique : 1 282/1 282, dans build/od-tests-1795280023466521000/results.json, après 855d1be (sources non commitées).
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
nécessaires. À cette date historique, le seuil global n’était pas atteint ; voir la requalification finale plus bas.

## Travaux restants avant la requalification du 21 novembre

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

## Requalification du 21 novembre — sources cbf4fdf

Les 1 282 comparaisons exactes et 32 contrôles E/S/locales sont réussis.
Les ELF ont été reconstruits à partir des mêmes empreintes de sources.
Paquets OD nouvellement signés, signatures publiques vérifiées et quatre
copies de fixtures provisionnées : build/od-qemu-fixtures-1795280250229456000.

Sur les anciennes ISO, cinq commandes OD sur fichier ont réussi en EL0 avant
le refus d’admission du premier pipe (statut 5, aucune exécution OD du pipe).
Un premier essai avait aussi révélé l’absence de la commande de réauthentification.
Ces échecs sont conservés. Le profil corrigé de bail déjà archivé est utilisé
pour le rejeu ; ces résultats ne sont pas transférés à ce nouveau profil.

| Octets / lignes | Traitement | Nova s | GNU s | Ratio | Verdict ≤ 1,10 |
|---:|---|---:|---:|---:|---|
| 128 / 9 | x1, mesure initiale avec time | 0,00508425 | 0,00461996 | 1,100497 | échec conservé |
| 1 048 576 / 65 537 | x1 | 0,0460211 | 0,0851499 | 0,540472 | réussi |
| 1 048 576 / 65 537 | fD | 0,0483934 | 0,138026 | 0,350611 | réussi |
| 1 048 576 / 65 537 | o2, -v | 0,0327777 | 0,0504675 | 0,649482 | réussi |
| 8 388 608 / 524 289 | fD aléatoire | 0,381250 | 1,110545 | 0,343300 | réussi |
| 8 388 608 / 524 289 | x1 aléatoire | 0,327847 | 0,638521 | 0,513447 | réussi |
| 128 / 9, par lancement | x1, blocs de 50 lancements directs | 0,00243443 | 0,00235998 | 1,031546 | réussi |

La mesure précise du démarrage utilise cinq paires alternées de blocs de
50 appels directs, après échauffement et vérification des sorties. Elle évite
l’exécutable time intermédiaire et conserve chaque durée, CPU et RSS avec wait4.
La médiane porte sur les moyennes par lancement des cinq blocs. Elle répond à
la dispersion de la première mesure, sans supprimer son dépassement. Les
mesures soutenues conservent cinq paires alternées et les journaux time -l.
Preuves : build/od-benchmark-1795280283336382000 et
build/od-benchmark-startup-1795280632038653000. Le ratio historique fD 1,188
reste conservé ; le convertisseur autonome optimisé corrige ce dépassement.

## Corrections supplémentaires en cours de validation

Les campagnes 1 295 comparaisons / 65 observations ont conservé une divergence
sur la largeur extrême et trois paniques sur l’option non ASCII `-é`.
La largeur est désormais contrôlée avant allocation ; le découpage du parseur
respecte les caractères et conserve les octets invalides sans remplacement.
Les adresses historiques gèrent l’absence de base et le débordement signé,
y compris la sortie partielle précédant l’erreur. Ces modifications nécessitent
une nouvelle construction, puis de nouveaux paquets signés et essais invités.

Le rejeu cbf4fdf sur les ISO de bail corrigé a déjà obtenu 8/8 sur AArch64/P9-512,
8/8 sur AArch64/P9-4096 et 8/8 sur x86_64/P9-512, avec arrêt SMP normal.
Ces observations ne sont pas attribuées aux sources modifiées après cbf4fdf.

## État avant requalification finale

1 621 comparaisons exactes réussissent. Les 113 contrôles E/S, locales et
identité ont 112 réussites et une divergence conservée : erreur de lecture sur
un répertoire suivie d’un fichier. Voir DIVERGENCE-LECTURE.md. Les assertions
restent strictes et la suite retourne 1. Les écritures courtes et l’erreur de
sortie injectées sont effectivement exercées sur Nova et GNU et concordent.

Les quatre profils invités cbf4fdf ont chacun réussi 8/8 commandes avec arrêt
SMP normal. La nouvelle matrice exécute chaque format et chaque alias ; elle
reste à qualifier sur les nouveaux paquets. Les pages de manuel roff françaises
et anglaises passent mandoc -Tlint et leur rendu a été vérifié.

Une campagne sur fichiers a été différée pour CPU externe occupé. Sur le
binaire 4437031a, les flux non seekable de 8 Mio ont donné 0,388010 / 1,109973 s
pour fD (ratio 0,349567), et 0,336725 / 0,641301 s pour x1 (ratio 0,525066).
Ces résultats ne sont pas attribués à la correction ultérieure d’indentation.
Le rejeu complet inclut désormais caractères et chaînes, en plus des nombres,
et conserve toutes les mesures défavorables précédentes.

## Performances du binaire d17b80f8 (sources identiques à 76ff8b9)

| Octets / lignes | Traitement | Nova s | GNU s | Ratio | Verdict ≤ 1,10 |
|---:|---|---:|---:|---:|---|
| 128 / 9 | -t x1, file | 0.002196141 | 0.002113208 | 1.039245 | réussi |
| 1048576 / 65537 | -t x1, file | 0.047832333 | 0.086189583 | 0.554967 | réussi |
| 1048576 / 65537 | -t fD, file | 0.048721542 | 0.135170042 | 0.360446 | réussi |
| 1048576 / 65537 | -v -t o2, file | 0.033331958 | 0.049871375 | 0.668359 | réussi |
| 1048576 / 65537 | -t c, file | 0.050770166 | 0.101016625 | 0.502592 | réussi |
| 1048576 / 13107 | -S 3, file | 0.007433666 | 0.007666625 | 0.969614 | réussi |
| 8388608 / 524289 | -t fD, file | 0.391126500 | 1.098072833 | 0.356194 | réussi |
| 8388608 / 524289 | -t x1, file | 0.351841000 | 0.637942084 | 0.551525 | réussi |
| 8388608 / 524289 | -t fD, pipe | 0.390533667 | 1.107600500 | 0.352594 | réussi |
| 8388608 / 524289 | -t x1, pipe | 0.351546250 | 0.635921042 | 0.552814 | réussi |

Les dix charges passent. Preuves brutes : build/od-benchmark-1795293915314437000.
Les conditions enregistrées satisfont les seuils de charge moyenne et de CPU
libre avant/après ; le verrou commun couvre toute la campagne. Le script ajoute
également un relevé ciblé des compilateurs/QEMU externes pour les prochains
rejeux ; ce relevé ne fait pas partie de cette campagne déjà lancée.
La mesure historique fD 1,188 et celle du démarrage 1,100497 restent conservées.
