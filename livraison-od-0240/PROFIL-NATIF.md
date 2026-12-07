# Profil natif OD — qualification en cours

Deux vrais ELF statiques ont été construits avec le script build-native-od.sh,
les cibles Rust aarch64-unknown-none-softfloat et x86_64-unknown-none, le linker
service.ld existant et le client nova-exec-client. Aucun rôle OD ajouté.
Ces constructions ne constituent pas une exécution invitée.

Le parseur et le moteur sont partagés. La conversion flottante utilise core/alloc,
sans snprintf ni bibliothèque Linux. La classification native des caractères
est ASCII ; les autres locales ne sont pas annoncées comme qualifiées.
Le profil de types reste celui du Mac ARM64 de référence. La taille et les
valeurs étendues du long double GNU x86_64 ne sont pas prises en charge.

Les droits sont ceux du bloc NXEXEC01. Les ouvertures passent par with_input,
les sorties par write_stdout/write_stderr. Aide et version rendent leur texte
avant toute ouverture de fichier métier. La preuve d’absence d’écriture P9
reste à exercer dans l’invité ; elle n’est pas déduite de la seule lecture du code.

## Préparation des essais

Les scripts existants paquet_lab.py, paquet_qemu.py et flux_qemu.py permettent
le provisionnement signé et les flux dans une copie de qualification.
Les ISO et genèses de référence sont conservées dans OS-worktrees sous
preuves-lancement-generique-elf. Leur service de fichiers est compilé avec
NOVA_PACKAGE_PUBLIC : un paquet OD nouvellement construit nécessite une
signature de l’autorité de test correspondante, ou une reconstruction du profil
avec une nouvelle autorité fictive. Les anciens paquets CUT/cat/témoin et leurs
signatures ne peuvent pas être réutilisés pour signer OD. Aucun contrôle
cryptographique n’a été désactivé et aucune signature n’a été fabriquée.

Les quatre profils AArch64/x86_64 × P9/512/P9/4096 ont chacun réussi
huit exécutions OD (fichiers et pipes) sur les binaires cbf4fdf, avec arrêt SMP
normal. La requalification des corrections ultérieures reste à consigner. Les preuves sont dans build/od-qemu-cbf4fdf-bail.
Le manuel fourni n’est pas encore enregistré dans le catalogue natif.

## Granularité stdin native

`components/libraries/process.rs:86` refuse un tampon de réception inférieur
à PIPE_FRAME (128 octets). L’adaptateur OD reçoit donc une trame complète,
puis applique -j/-N à ses octets. Le rendu respecte la limite ; la consommation
physique de stdin peut dépasser -N jusqu’à la fin de cette trame. Le transport
ne propose pas de remise en file du suffixe. L’équivalence byte-granulaire avec
GNU sur ce point exige un arbitrage distinct de l’interface partagée. Cette
limite n’est pas masquée et aucun changement du client commun n’est effectué.

## Réserve ARC-026 précise

Le lecteur natif `components/shell/manual.rs:69` consulte exclusivement
`documentation::lookup`, dont `components/libraries/documentation.rs:1128`
recherche une page dans le tableau embarqué PAGES. OD n’y figure pas et aucun
chargement d’une page fournie par un paquet installé n’est exposé ici.
Le document original man-od.md est livré, mais `man od` ne peut pas être intégré
par les seuls fichiers OD. Ajouter cette entrée ou un fournisseur dynamique
modifierait le catalogue partagé, exclu du mandat actuel.

La voie documentaire sans capacité métier du shell passe également par le
catalogue et `executor::document`, avec des canaux métier nuls. L’ELF OD rend
son aide avant ouverture métier ; cela ne prouve pas l’absence de mutations
P9 du lanceur générique (les traces montrent la préparation et le retrait de
TMP). La qualification ARC-026 ordinaire exige donc l’intégration de la route
documentaire partagée, sans création d’un rôle statique OD. Elle reste ouverte.

Le client sait décoder les bits de présentation (UTF-8, français, compatibilité)
dans NXEXEC01. Le constructeur de la configuration de ce profil, dans
`novaOS/kernel/src/sched/process/ipc/exec_snapshot_lab.rs:166`, initialise
l’en-tête à zéro et ne renseigne pas le mot 56–63 avant d’ajouter argv.
La route observée ne transmet donc pas une sélection LANG française à OD.
L’adaptateur consomme les champs disponibles, mais la preuve de propagation
BCP47 dans le véritable lancement exige un raccord partagé distinct.

## Erreurs de canaux et portée des preuves

Le client natif exprime une fermeture ou révocation de canal par un code
`runtime` ; `guest::run` transforme un échec en statut 1. Il n’émet pas un
signal POSIX SIGPIPE. La comparaison Darwin du consommateur fermé est donc
une preuve macOS, pas une qualification de cette sémantique native.
Les diagnostics natifs spécifiques aux capacités sont conservés ; ils ne sont
pas présentés comme des errno POSIX simulés.

Le témoin NXFLUX du banc expose les 64 premiers octets et le compte total.
Les cas dont stdout et stderr tiennent chacun dans cette borne peuvent être
comparés intégralement. Les diagnostics plus longs et l’aide complète ne sont
pas qualifiés octet par octet par ce témoin. Les pages man et la route publique
ARC-026 restent des réserves séparées, même si --version réussit dans l’ELF.

Le corpus supplémentaire conserve le préfixe textuel de 12 octets et ajoute
les motifs IEEE de zéro signé, infinis, NaN, sous-normaux et valeurs maximales,
puis les entiers signés/non signés. Il reste dans le seul objet attesté par
NXScope1 ; aucun second objet ni droit supplémentaire n’est autorisé.
Son empreinte figure dans les nouveaux manifestes et rapports. Les preuves
cbf4fdf du corpus antérieur ne sont pas transférées à ce nouveau jeu.
