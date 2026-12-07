# OD macOS : descripteurs standard hérités

Bug : le runtime Rust réouvrait des descripteurs standard initialement fermés sur /dev/null avant main. De plus, la façade std::io::Stdout pouvait masquer EBADF. OD rendait alors 0 au lieu de 1 et perdait les diagnostics de lecture/écriture. La première implantation concernée est cbf4fdf6e13716a0b08f0ab61ea41e5b7ec7faa7 : introduction de host.rs avec std::io::stdout et sans conservation des descripteurs hérités. Cette attribution vient de l'historique du code ; le défaut a été reproduit sur le binaire de reprise, sans bissection binaire de toutes les révisions.

Correction limitée à l'adaptateur Darwin : constructeur Mach-O sans allocation pour relever les trois états avant le runtime ; restitution des seuls descripteurs hérités fermés ; écriture via write de libSystem, avec gestion normale de Write/BufWriter et erreurs conservées. Aucune modification du moteur ou de la configuration du Mac. Aucun File n'est créé depuis un descripteur connu fermé. La fermeture de stdin utilisée et l'ordre des diagnostics sont conservés. Quand stdout est déjà non inscriptible, le tampon de secours suit BUFSIZ Darwin (1024, SDK _stdio.h), pour ne pas différer l'erreur au-delà des opérandes suivants.

Les 86 recettes permanentes comprennent les sept combinaisons de fermetures 0/1/2, les entrées nommées et stdin répété, les limites, l'aide, la version, les erreurs, et deux assertions de sûreté indépendantes de GNU. Les deux variantes du défaut GNU sur lecture échouée suivie d'un fichier restent des différences strictes, documentées séparément. Les sorties ne sont pas normalisées. Les anciens cas en échec sont conservés dans les preuves OS-build puis OS-archives.

# English

Rust startup reopened inherited closed standard descriptors on /dev/null, and std::io::Stdout could hide EBADF. OD incorrectly succeeded and omitted read/write diagnostics. The Darwin-only adapter now records descriptor state in an allocation-free Mach-O initializer, restores only inherited closures, and writes through libSystem write while retaining normal buffered I/O and errors. It never constructs a File from a descriptor known to be closed. Used stdin is closed with its diagnostic, and an already unwritable stdout uses Darwin's 1024-byte BUFSIZ fallback to preserve error ordering. No engine, kernel or Mac configuration change is involved.

The permanent 86-case suite exercises every nonempty combination of closed standard descriptors, named files, repeated stdin, limits and documentation. Two strict mismatches stem from the documented GNU uninitialized-buffer defect; independent assertions require Nova to render all initialized input bytes. Earlier failed observations remain available. The first affected implementation is cbf4fdf6e13716a0b08f0ab61ea41e5b7ec7faa7, identified from source history; the restored binary reproduces the defect, but all revisions were not bisected as binaries.

## Reprise finale : interruptions, fermetures et SIGPIPE

La reprise a reproduit cinq écarts : une lecture EINTR réessayée silencieusement, trois erreurs différées de fermeture ignorées (stdout, stderr et fichier) et SIGPIPE ignoré par le parent rétabli à tort à sa disposition par défaut. L'injection d'écriture EINTR a ensuite révélé le même réessai implicite dans Write::write_all. Les traces initiales sont conservées.

L'adaptateur conserve désormais la disposition héritée SIGPIPE avant le runtime, remonte EINTR en lecture et en écriture, et contrôle les fermetures explicites, y compris celle d'un fichier entièrement sauté. Il ne réessaie pas close après erreur et ne crée aucun descripteur supplémentaire. La fermeture stderr en échec ne tente pas d'y écrire un diagnostic. Ces corrections sont limitées à host.rs et platform.rs.

Binaire corrigé : `97f56ff2d95f92e290fdfb9ddaaff1cd25f0f22d45998a71452441fcd0b6b7e3`.
Recettes : 3/3 lectures injectées, 5/5 fermetures, 3/3 SIGPIPE (défaut, ignoré, bloqué), 114/114 options/locales, 1621/1621 comparaisons différentielles. E/S général : 113/114 ; régressions : 84/86 strictes, deux assertions Nova de sûreté réussies. Les trois désaccords stricts restants sont les variantes déjà documentées du défaut GNU après erreur de lecture. Aucun résultat n'est transformé en succès.

Le banc d'options utilise le même argv[0] `od` pour les deux exécutables, sans normaliser les sorties. Les 25 échecs initiaux liés à des chemins argv[0] différents restent conservés.

## Final resume (English)

The resumed tests exposed an implicit EINTR read retry, ignored stdout/stderr/file close errors, and incorrect resetting of inherited ignored SIGPIPE. Injected write EINTR additionally exposed Write::write_all's implicit retry. The Darwin adapter now preserves inherited SIGPIPE, reports interrupted reads/writes, and checks explicit closes, including completely skipped files. It never retries close or emits a diagnostic to failed stderr. No kernel or engine source changed.

The corrected binary passes 1621 differential cases, 114 option/locale cases, 3 injected reads, 5 close faults and 3 SIGPIPE states. Strict general I/O remains 113/114 and descriptor regressions 84/86 because of the independently demonstrated GNU read-error defect; Nova's safety assertions pass. Initial failures and exact output evidence remain available. The option harness supplies identical argv[0] to both executables and does not normalize output.

## Dernier fichier entièrement sauté : diagnostic de fermeture

Un sixième cas injecte EIO lors de la fermeture du seul fichier, entièrement sauté par `-j65537` sur 65 536 octets. L'adaptateur marquait trop tard la réussite de l'ouverture : après cette fermeture fautive, il omettait le diagnostic final de saut au-delà de l'entrée. Le marqueur est désormais posé immédiatement après File::open réussi. Le défaut appartient au chemin de fermeture explicite introduit par `f822babad664082f23507a4ef1a82b5f211d7821` ; le contre-exemple et ses deux sorties sont conservés dans `od-close-last-1796664503708888000`.

Le Mach-O final `ab7a5a4b7f9882cc1efc18fd3b0a00374edff2a8ea40689ee7e7357541c64b55` réussit les six fermetures, trois lectures injectées, trois dispositions SIGPIPE, 114 options/locales et 1 621 comparaisons. Les écarts GNU connus restent 1/114 en E/S et 2/86 dans les régressions ; aucun nouvel écart. Dix charges de performance passent individuellement le plafond 1,10.

## Entirely skipped final file (English)

The sixth close-fault case injects EIO when closing the only input, after `-j65537` skips its 65,536 bytes. The adapter marked a successful open too late and omitted the final cannot-skip diagnostic after the close failure. It now records success immediately after File::open. This defect belongs to the explicit-close path introduced in f822babad664082f23507a4ef1a82b5f211d7821; the original counterexample remains preserved.

The final ab7a5a4b binary passes six close faults, three injected reads, three SIGPIPE dispositions, 114 option/locale cases and 1,621 differential cases. The known GNU mismatches remain one of 114 general I/O checks and two of 86 regressions, with no unexpected mismatch. All ten performance workloads satisfy 1.10 individually.
