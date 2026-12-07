# OD 0.24.0 — développement incomplet

Worktree : `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240`.
Branche : `codex/od-natif-0240`. Base distante vérifiée :
`a3efdbb70d652f2687e7bbf31e27872fbe05c3a1`. Le checkout principal est préservé.
Les résultats et réserves sont dans [AVANCEMENT.md](AVANCEMENT.md),
[MATRICE.md](MATRICE.md), [PROFIL-NATIF.md](PROFIL-NATIF.md) et
[DIVERGENCE-LECTURE.md](DIVERGENCE-LECTURE.md).

## Construction et utilisation sur le Mac

Depuis le worktree :

```sh
sh livraison-od-0240/build-od.sh
build/od-cargo/release/od -An -tx1 fichier.bin
build/od-cargo/release/od --endian=big -tfD -N64 fichier.bin
build/od-cargo/release/od --help
sh livraison-od-0240/tests-options-od.sh
sh livraison-od-0240/benchmark-od.sh
# Sous-ensemble des deux grandes charges stdin non seekable :
sh livraison-od-0240/benchmark-od.sh pipes
```

Le Mach-O ARM64 dépend de libSystem Darwin ; aucune installation ni modification
du PATH n’est faite. Rust, Cargo et les outils Apple de liaison doivent être
présents. Les scripts utilisent des répertoires build propres au worktree et
le TMPDIR commun autorisé. Compilation et qualification attendent le verrou
atomique `.qualification-utilitaires-exclusive.lock` dans OS-worktrees.

`build-native-od.sh` produit les ELF statiques dans
`build/od-native/{aarch64-unknown-none-softfloat,x86_64-unknown-none}/release/od`.
Une construction n’est pas une preuve d’exécution invitée. Les scripts de
laboratoire utilisent uniquement des copies d’images fictives et des paquets
OD signés spécifiquement. Aucune clé privée ne doit entrer dans Git ou les archives.

## Référence et provenance

Oracle `/opt/homebrew/bin/god`, GNU coreutils 9.12, SHA-256
`d2a6fc516ec0745eded51099914c5ed51fd006c9251a086b90bf914611ace71d`.
Dépôt officiel <https://git.savannah.gnu.org/git/coreutils.git> ; tag v9.12,
objet `d71f03761e55d88272bbc3c04261b517a630210e`, commit
`c0f8514d989184921d9b12a4d103a7b23abc5af8`.
Manuel officiel : <https://www.gnu.org/software/coreutils/manual/coreutils.html>.
Les références GPL demeurent dans build/od-reference, hors archive MIT.
L’implémentation et les tests Nova sont originaux ; [DEPENDANCES.md](DEPENDANCES.md)
décrit les interfaces et licences. GNU n’est invoqué que par les bancs.

## Preuves et limites

Chaque passage différentiel conserve les sorties divergentes et le SHA du
binaire dans un répertoire horodaté. Le banc ne normalise pas les sorties.
L’aide et la version portent volontairement l’identité NovaOS et ne sont pas
revendiquées identiques à GNU. Les manuels originaux sont [français](man-od.md) et [anglais](man-od.en.md).

Le transport natif limite les arguments UTF-8 à 32 et 2 560 octets encodés.
Les trames stdin sont reçues par unités minimales de 128 octets ; une limite
-N peut donc consommer physiquement un suffixe inutilisé. Ces contrats partagés
ne sont pas modifiés. L’intégration du manuel et les types étendus x86_64 restent
à qualifier. Le profil numérique testé est celui de GNU macOS ARM64.

Les archives portent explicitement l’état incomplet tant que tous les critères
fonctionnels, invités et de performance ne sont pas satisfaits. Leur manifeste
est relu après décompression. Aucun push, aucune fusion main ni aucun tag n’est
autorisé au titre d’une livraison terminée avant satisfaction de ces critères.

## Rejouer le laboratoire et construire l’archive

Après construction des deux ELF, `build-fixture-od.sh` construit l’outil de
provisionnement fictif. `prepare-qemu.py CHEMIN_NEUF` signe les paquets OD,
contrôle leur signature publique et prépare les quatre copies sous verrou.
`qemu-od.py CHEMIN_FIXTURES CHEMIN_PREUVES_NEUF` lance les quatre profils,
également sous verrou. Ces scripts utilisent l’autorité et les ISO de
laboratoire déjà présentes localement ; leurs fichiers privés ne sont pas fournis.

`python3 livraison-od-0240/artifacts.py archive` attend le même verrou,
contrôle la correspondance des trois binaires avec les sources et les derniers
essais macOS, puis crée et décompresse l’archive pour relire toutes les empreintes.
Les images et le signataire privé restent exclus. La bibliothèque io-fault.c
sert uniquement à injecter des défauts dans les processus du banc macOS via
leur environnement ; elle n’est jamais liée aux exécutables livrés.

Les pages roff originales `man-od.fr.1` et `man-od.en.1` sont aussi fournies,
rendues et vérifiées avec mandoc. Consultation locale sans installation :
`mandoc -Tutf8 livraison-od-0240/man-od.fr.1` (ou `.en.1`). Leur présence
n’enregistre pas `man od` dans le catalogue NovaOS partagé.

Le mode `artifacts.py archive-incomplete` permet de conserver une livraison
explicitement incomplète avec ses échecs : les tests restent en échec et leur
nombre figure dans verification.json. Il ne modifie aucune assertion des bancs.
