# Matrice de compatibilité OD — état de travail

Référence : GNU coreutils v9.12, commit c0f8514d989184921d9b12a4d103a7b23abc5af8.
Sources examinées : src/od.c (usage, formats, options, chaînes, offsets),
tests/od/od-float.sh, od-multiple-t.sh, od-j.sh, od-N.sh, od-endian.sh,
od-x8.sh, big-w.sh et od.pl. Les régressions étudiées portent sur la précision,
les mélanges, les sauts, la consommation de stdin, les chaînes limitées,
les largeurs et les diagnostics. Les scénarios Nova sont écrits indépendamment.
Le chapitre od du manuel officiel (doc/coreutils.texi, nœud od invocation)
a été recoupé avec le parseur et le moteur ; les réserves de validation
ci-dessous restent distinctes de cette revue.

| Famille | Mise en œuvre | Preuves actuelles | Réserves |
|---|---|---|---|
| -a/b/c/d/f/i/l/o/s/x | Formats cumulatifs | Cas dédiés, mélanges, C/en_US/fr_FR UTF-8 | Autres locales non exercées |
| -D/e/F/H/X/I/L/O/B/h | Alias historiques | Cas dédiés et mélanges négatifs | Corpus fini reproductible |
| -A, --address-radix | d/o/x/n, premier caractère | Quatre bases, préfixe xjunk, diagnostics bruts UTF-8/non UTF-8 | Aucune divergence observée |
| -j, --skip-bytes | Saut concaténé, nombres/suffixes | Sauts concaténés, suffixes, débordements et erreurs | Limite native des trames stdin |
| -N, --read-bytes | Limite après saut | Zéro, limites, chaînes, débordements, stdin partagé | Consommation native par trames |
| -t, --format | a/c/d/o/u/x/f, tailles, z, répétitions | Tailles, mélanges, EOF partiels | Types étendus x86_64 non implémentés |
| -v, --output-duplicates | Suppression ou conservation | Zéros répétés, tous formats, mélanges | Corpus fini reproductible |
| -w, --width | Valeur attachée/longue, valeur absente 32 | Multiples, zéro, largeur énorme, précédence fichier/saut | Allocation extrême refusée avec diagnostic |
| -S, --strings | NUL ou fin de limite explicite | Longue/courte, minimum zéro, limites, allocation extrême | Mémoire proportionnelle à la chaîne ; boucle GNU avec -S0 et limite finie, voir DIVERGENCE-LECTURE.md |
| --endian | little/big, argument séparé, préfixes | Mélanges, préfixes, séparé, invalides et octets non UTF-8 | Aucune divergence observée |
| --traditional | Offset et étiquette | Offsets/étiquettes, -An, débordement et sortie partielle | Corpus fini reproductible |
| --help, --version | Textes originaux bilingues, identité Nova | BCP47, identité, diagnostic préalable, erreurs de sortie | Route documentaire partagée : 36/36 consultations sur quatre profils ; intégration MOE en attente |
| --, -, fichiers multiples | Flux et opérandes en octets sur macOS | Fichiers absents/refusés, pipes, stdin partagé, erreurs injectées | Divergence GNU après erreur de lecture ; voir DIVERGENCE-LECTURE.md |
| POSIXLY_CORRECT | Arrêt au premier opérande sur macOS | Arrêt au premier opérande vérifié sur Mac | Propagation native du drapeau à qualifier |
| Diagnostics/statuts | Erreurs communes, stderr, échec 1 | 300 mélanges négatifs, sorties exactes, injections actives | Divergence GNU conservée ; erreurs de capacités propres à NovaOS |

Le corpus contient des comparaisons exactes, sans normalisation de stdout/stderr.
Une copie intacte de god nommée od permet de comparer les diagnostics sous le
même nom ; son contenu est vérifié avant la campagne. Aide et version sont des
interfaces NovaOS distinctes : elles ne sont pas déclarées identiques à GNU.

Les résultats horodatés sont dans OS-build/od/od-tests-*/results.json, puis conservés dans OS-archives/od. Chaque nouveau
rapport contient le SHA-256 du binaire, HEAD et l’état du travail. Les échecs sont
conservés avec leurs entrées et les deux sorties ; ils ne deviennent pas des
réussites attendues pour rendre une campagne verte.

## Profil des tailles, explicitement distinct de l’ISA d’exécution

| Type demandé | macOS ARM64 GNU 9.12 et Nova | ELF Nova AArch64/x86_64 | Réserve |
|---|---:|---:|---|
| d/o/u/x C ou 1 | 1 | 1 | aucune simulation de taille |
| d/o/u/x S ou 2 | 2 | 2 | signé/non signé, deux endian |
| d/o/u/x I ou 4 | 4 | 4 | signé/non signé, deux endian |
| d/o/u/x L ou 8 | 8 | 8 | signé/non signé, deux endian |
| fH, f2 | IEEE binary16, 2 | identique | tous les 65 536 motifs testés sur Mac |
| fB | bfloat16, 2 | identique | tous les 65 536 motifs testés sur Mac |
| fF, f4 | IEEE binary32, 4 | identique | corpus aléatoire, cas spéciaux |
| fD, fL, f8, f | IEEE binary64, 8 | identique | profil GNU ARM64 explicite |
| f16 / long double étendu x86 | indisponible dans l’oracle Mac | indisponible | aucune équivalence avec GNU x86 étendu revendiquée |

Les tests ne remplacent pas un format absent par un format approximatif :
les tailles refusées produisent un diagnostic. La cible x86_64 exécute le profil
numérique indiqué ; elle n’hérite pas implicitement du long double de GNU/Linux.

## Correspondance avec les scénarios originaux

`differential.py` construit la matrice des 43 formats sur six longueurs, les
600 mélanges de graine 2700240, chaque alias, les options longues, les quatre
bases, les répétitions, les suffixes et les erreurs de tailles. Les cas en fin
de fichier couvrent les précédences d’erreurs, les largeurs extrêmes, les
étiquettes historiques, leur débordement et les sorties partielles.
`io-checks.py` vérifie les trois locales disponibles, les chemins et arguments
non UTF-8, le mode POSIX, les erreurs de fichiers, stdin partagé seekable et
pipe, SIGPIPE, RLIMIT_FSIZE et la sélection documentaire BCP47.
Les comptes et le statut de chaque campagne sont ceux des rapports horodatés ;
la présence d’un scénario dans le script ne constitue pas une réussite.

Les cas observés sont reliés explicitement dans [COUVERTURE-OPTIONS.md](COUVERTURE-OPTIONS.md) et [couverture-options.json](couverture-options.json). Le [rapport final](QUALIFICATION.md) distingue comparaisons strictes, sûreté indépendante, laboratoire et intégration ordinaire.
