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
| -a/b/c/d/f/i/l/o/s/x | Formats cumulatifs | Cas dédiés et mélanges aléatoires | Locales hors C à qualifier |
| -D/e/F/H/X/I/L/O/B/h | Alias historiques | Cas dédiés | Interactions historiques à étendre |
| -A, --address-radix | d/o/x/n, premier caractère | Quatre bases, préfixe xjunk | Diagnostics non-ASCII |
| -j, --skip-bytes | Saut concaténé, nombres/suffixes | Saut simple et hexadécimal | Tous suffixes et erreurs à compléter |
| -N, --read-bytes | Limite après saut | Zéro, courte limite, chaînes | Erreurs et débordements à compléter |
| -t, --format | a/c/d/o/u/x/f, tailles, z, répétitions | Tailles, mélanges, EOF partiels | Types étendus x86_64 non implémentés |
| -v, --output-duplicates | Suppression ou conservation | Zéros répétés et format o2 | Interactions historiques ajoutées à revoir |
| -w, --width | Valeur attachée/longue, valeur absente 32 | Largeurs multiples et zéro refusé | Valeurs énormes et diagnostics |
| -S, --strings | NUL ou fin de limite explicite | Longue/courte, minimum zéro, limites | Très longues chaînes, locales |
| --endian | little/big, argument séparé, préfixes | Mélanges big/little, séparé | Diagnostic des valeurs invalides |
| --traditional | Offset et étiquette | Quelques cas nominaux | Tous opérandes négatifs et erreurs |
| --help, --version | Textes originaux bilingues, identité Nova | Construction ; revue du code | Matrice ARC-026 et fermeture stdout |
| --, -, fichiers multiples | Flux et opérandes en octets sur macOS | Stdin testé | Fichiers, pipes et erreurs à élargir |
| POSIXLY_CORRECT | Arrêt au premier opérande sur macOS | Ajout en cours | Tests à exécuter ; environnement natif distinct |
| Diagnostics/statuts | Erreurs communes, stderr, échec 1 | Quelques cas négatifs exacts | Exhaustivité non démontrée |

Le corpus contient des comparaisons exactes, sans normalisation de stdout/stderr.
Une copie intacte de god nommée od permet de comparer les diagnostics sous le
même nom ; son contenu est vérifié avant la campagne. Aide et version sont des
interfaces NovaOS distinctes : elles ne sont pas déclarées identiques à GNU.

Les résultats horodatés sont dans build/od-tests-*/results.json. Chaque nouveau
rapport contient le SHA-256 du binaire, HEAD et l’état du travail. Les échecs sont
conservés avec leurs entrées et les deux sorties ; ils ne deviennent pas des
réussites attendues pour rendre une campagne verte.
