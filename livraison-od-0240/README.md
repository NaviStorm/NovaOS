# OD 0.24.0 — qualification et intégration séparées

Les exécutables conservés sont référencés dans [LIVRAISON.json](LIVRAISON.json). Le [bilan de clôture](CLOTURE.md) décrit les archives vérifiées, le nettoyage et les réserves.

Le [rapport de qualification](QUALIFICATION.md) et ses [empreintes de preuves](qualification-finale.json) font référence pour cette reprise. Les correctifs Darwin sont isolés dans `f822babad664082f23507a4ef1a82b5f211d7821` et `c8957b28f972aff5108b7544dae7166aa8c51ea6`. Le lancement ordinaire sur main reste indisponible ; le scénario à douze ouvertures conserve son expiration de bail. Ces limites ne sont pas masquées par les réussites des ELF de laboratoire.

[English](README.en.md). Mandat 73971. Le lot partagé est isolé dans 33bfa7c6 ; le correctif E/S macOS dans 4879391f. Aucune intégration main sans décision MOE. Voir [la justification du lot partagé](LOT-PARTAGE.md).

Worktree : `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240`.
Branche : `codex/od-natif-0240`. Base distante vérifiée :
`e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9` (base de reprise actualisée). Le checkout principal est préservé.
Les résultats et réserves sont dans [AVANCEMENT.md](AVANCEMENT.md),
[MATRICE.md](MATRICE.md), [PERFORMANCES.md](PERFORMANCES.md), [PROFIL-NATIF.md](PROFIL-NATIF.md) et
[DIVERGENCE-LECTURE.md](DIVERGENCE-LECTURE.md).

## Construction et utilisation sur le Mac

Depuis le worktree :

```sh
sh livraison-od-0240/build-od.sh
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/od/od-cargo/release/od -An -tx1 fichier.bin
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/od/od-cargo/release/od --endian=big -tfD -N64 fichier.bin
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/od/od-cargo/release/od --help
sh livraison-od-0240/tests-options-od.sh
sh livraison-od-0240/benchmark-od.sh
# Sous-ensemble des deux grandes charges stdin non seekable :
sh livraison-od-0240/benchmark-od.sh pipes
```

Le Mach-O ARM64 dépend de libSystem Darwin ; aucune installation ni modification
du PATH n’est faite. Rust, Cargo et les outils Apple de liaison doivent être
présents. Les scripts construisent exclusivement dans `OS-build/od` et utilisent
`OS-build/od/tmp` comme TMPDIR. Les preuves durables vont dans `OS-archives/od`. Compilation et qualification attendent le verrou
atomique `.qualification-utilitaires-exclusive.lock` dans OS-worktrees.

`build-native-od.sh` produit les ELF statiques dans
`OS-build/od/od-native/{aarch64-unknown-none-softfloat,x86_64-unknown-none}/release/od`.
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
Les références GPL restaurées demeurent dans `OS-archives/od/reprise-20261207/build/od-reference`, hors archive MIT.
L’implémentation et les tests Nova sont originaux ; [DEPENDANCES.md](DEPENDANCES.md)
décrit les interfaces et licences. GNU n’est invoqué que par les bancs.

## Preuves et limites

Chaque passage différentiel conserve les sorties divergentes et le SHA du
binaire dans un répertoire horodaté. Le banc ne normalise pas les sorties.
L’aide et la version portent volontairement l’identité NovaOS et ne sont pas
revendiquées identiques à GNU. Les manuels originaux sont [français](man-od.md) et [anglais](man-od.en.md).

Le transport natif limite les arguments UTF-8 à 32 et 2 560 octets encodés.
L’interface historique reçoit des messages entiers de 128 octets maximum ; -N peut
consommer un suffixe inutilisé. Le lot partagé propose une réception partielle,
mais l’adaptateur OD ne l’utilise pas encore et son intégration attend la MOE.
La route documentaire partagée est exercée sur les quatre profils ; elle reste
distincte du véritable lancement d’un ELF signé dans le banc historique. Le
profil numérique testé est explicitement celui de GNU macOS ARM64 ; aucun
long double étendu GNU x86_64 n’est simulé.

Les archives portent explicitement l’état incomplet tant que tous les critères
fonctionnels, invités et de performance ne sont pas satisfaits. Leur manifeste
est relu après décompression. La publication de la branche OD est autorisée par le mandat 73971 avec ses
réserves explicites ; elle ne vaut ni validation du lot partagé, ni fusion dans
main, ni livraison ordinaire qualifiée. Aucun tag n’est demandé.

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
`mandoc -Tutf8 livraison-od-0240/man-od.fr.1` (ou `.en.1`). Le catalogue partagé utilise désormais les manuels Markdown originaux ; sa
qualification est décrite séparément de celle du binaire OD.

Le mode `artifacts.py archive-incomplete` permet de conserver une livraison
explicitement incomplète avec ses échecs : les tests restent en échec et leur
nombre figure dans verification.json. Il ne modifie aucune assertion des bancs.


## Régressions complémentaires

`regressions-od.py` exerce les descripteurs standard hérités fermés et les sorties sûres après défaut GNU. `read-faults-od.py` injecte des lectures courtes, EINTR et EIO dans les seuls processus du banc. Leurs rapports conservent les différences exactes, l'activité de l'injection et l'empreinte du binaire. Les comparaisons strictes qui rencontrent le défaut GNU ne sont pas transformées en réussites.
