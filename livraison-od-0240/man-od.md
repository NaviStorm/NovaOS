# od — NovaOS 0.24.0

Manuel original MIT. Interface documentaire native : intégration non qualifiée.

`od [OPTIONS] [FICHIER...]` concatène les fichiers et affiche leurs octets.
Sans opérande, ou avec `-`, il lit le flux standard. Les erreurs vont sur stderr.
Un succès rend 0 ; une erreur rend 1. La fermeture d’un pipe sur macOS relève
également de SIGPIPE. Le programme ne modifie aucun fichier d’entrée.

`-t TYPE` ajoute des formats : `a` noms ASCII sur sept bits, `c` caractères,
`d` décimal signé, `u` décimal non signé, `o` octal, `x` hexadécimal,
`f` flottant. Les formats numériques acceptent des tailles ; les types entiers
acceptent C/S/I/L, les flottants H/B/F/D/L. `z` ajoute un aperçu des caractères.
Le profil actuel suit les tailles de l’oracle macOS ARM64 : C=1, S=2, I=4,
L entier=8 ; H/B=2, F=4, D/L flottant=8. Ce profil ne prétend pas reproduire
le long double du GNU x86_64 : cette matrice reste à qualifier séparément.

Les raccourcis `-a -b -c -d -f -i -l -o -s -x` ajoutent respectivement
les formats a/o1/c/u2/fF/dI/dL/o2/d2/x2. Les alias historiques GNU
D/e/F/H/X/I/L/O/B/h sont aussi reconnus. Les formats s’accumulent.

`-A` ou `--address-radix` sélectionne d/o/x/n. `-j` ou `--skip-bytes`
saute des octets sur l’entrée concaténée. `-N` ou `--read-bytes` limite
la conversion. `--endian=big|little` fixe l’ordre des octets numériques.
`-w[N]` ou `--width[=N]` choisit le nombre d’octets par ligne ; une valeur
absente après -w signifie 32 ; sans option -w, la largeur vaut 16. Une largeur non multiple des unités est ajustée avec
avertissement. `-v` ou `--output-duplicates` conserve les répétitions.

`-S N` ou `--strings[=N]` recherche les suites imprimables terminées par NUL
ou par la limite explicite de lecture. Sans valeur, la forme longue utilise 3.
Le mode chaînes et les formats explicites sont incompatibles. Une chaîne
candidate nécessite une mémoire proportionnelle à sa longueur.

Les quantités acceptent le préfixe octal 0, le préfixe hexadécimal 0x et
les multiplicateurs b=512, K=1024, KB=1000, KiB=1024, puis M/G/T/P/E/Z/Y/R/Q
avec contrôle des débordements.

Les offsets historiques sont octaux ; un point final choisit le décimal,
et b multiplie par 512. `--traditional` autorise une étiquette de départ.
`--` termine les options. Les préfixes non ambigus des options longues sont
reconnus. `--help` affiche l’aide ; `--version` affiche la version et la licence.
Ces options sont traitées avant les ouvertures métier.

La langue documentaire suit BCP47 via la bibliothèque commune : français
pour une langue principale fr valide, anglais sinon. La version et la licence
identifient NovaOS, sans emprunter l’identité GNU.

L’ELF utilise les droits délégués de lecture de fichiers ou de stdin et
les sorties stdout/stderr du client natif. Les limites du bloc de lancement
et l’enregistrement du manuel dans le catalogue système restent des réserves
d’intégration. Aucun rôle statique OD n’a été ajouté.
