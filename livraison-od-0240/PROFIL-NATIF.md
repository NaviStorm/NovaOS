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

Les quatre profils AArch64/x86_64 × P9/512/P9/4096 restent non exécutés.
Le manuel fourni n’est pas encore enregistré dans le catalogue natif.

## Granularité stdin native

`components/libraries/process.rs:86` refuse un tampon de réception inférieur
à PIPE_FRAME (128 octets). L’adaptateur OD reçoit donc une trame complète,
puis applique -j/-N à ses octets. Le rendu respecte la limite ; la consommation
physique de stdin peut dépasser -N jusqu’à la fin de cette trame. Le transport
ne propose pas de remise en file du suffixe. L’équivalence byte-granulaire avec
GNU sur ce point exige un arbitrage distinct de l’interface partagée. Cette
limite n’est pas masquée et aucun changement du client commun n’est effectué.
