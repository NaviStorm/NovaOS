# Rejeu 04B / 04B replay

FR — Partir d’une révision revue contenant ce dossier. Définir BASE_OS sur un checkout isolé existant du témoin avec historique, BUILD sur OS-build et UTILS, FS, SDK, KERNEL sur les quatre dépôts locaux complets. SDK doit aussi fournir ses outils qualifiés au SHA de livraison. Employer des chemins physiques absolus sans espace ni virgule. Aucun téléchargement. Préinstaller les outils de [qualification](qualification.json), le cache Cargo, les cibles Rust Darwin, nues et UEFI utilisées ci-dessous. Garder au moins 30 Gio disponibles au-delà du pic. Un seul écrivain. Le profil de registre macOS utilise explicitement Apple Clang. Les commandes de compilation ne démarrent aucune image.

EN — Start at a reviewed revision containing this directory. Set BASE_OS to an existing isolated control checkout with history, BUILD to OS-build and UTILS, FS, SDK, KERNEL to the four complete local repositories. SDK must also provide the qualified tools at the delivery SHA. Use absolute physical paths without spaces or commas. Install the [recorded tools](qualification.json), Cargo cache and the Darwin, bare and UEFI Rust targets beforehand. No downloads. Maintain 30 GiB free beyond peak usage. Use a single writer. The macOS registry profile explicitly selects Apple Clang. No image is started.

## Témoins et candidat / Control and candidate

```sh
set -eu
: "${BASE_OS:?}" "${BUILD:?}" "${UTILS:?}" "${FS:?}" "${SDK:?}" "${KERNEL:?}"
os=$(pwd -P)
q="$os/components/raccordement/novakernel"
py=$(command -v python3)
base=f1b0373a5811287064add8238c3b1483e42e60bd
rev=fb3a24181d16a8d42cc44886c50edc3f7f4e930b
test "$(git -C "$BASE_OS" rev-parse HEAD)" = "$base"
test "$(git -C "$SDK" rev-parse HEAD)" = df8e59aafca7ca75aa57413f09644721fd7a99ec
shasum -a 256 -c "$q/SHA256SUMS"
df -k "$BUILD"
work=$(mktemp -d "$BUILD/kernel04b.XXXXXXXX")
out="$work/assembly"
export TMPDIR="$work/" NOVAOS_TMPDIR="$work" PYTHONDONTWRITEBYTECODE=1
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1
unset MAKEFLAGS GNUMAKEFLAGS MAKEFILES CARGO_TARGET_DIR RUSTFLAGS CARGO_ENCODED_RUSTFLAGS
unset RUSTC_WRAPPER RUSTC_WORKSPACE_WRAPPER RUSTC
export COREUTILS_REPO="$UTILS" NOVAFS_REPO="$FS" NOVASDK_REPO="$SDK" NOVAKERNEL_REPO="$KERNEL" ASSEMBLY="$out"

direct() {
    if test "$side" = candidate; then
        "$py" -B components/novacoreutils.py run -- "$@"
    else
        "$@"
    fi
}
pair() (
    cd "$out"
    for arch in aarch64 x86_64; do
        make -j8 -C novaOS ARCH="$arch" kernel
    done
    direct sh novaOS/boot/diagnostic-5w/construire.sh novaOS/build/04b-5w
    export RUSTC="$(rustup which --toolchain stable rustc)"
    for target in x86_64-unknown-none aarch64-unknown-none-softfloat x86_64-unknown-uefi; do
        direct rustup run stable cargo build --release --offline --locked --target "$target" \
          --manifest-path novaOS/boot/diagnostic-5u/Cargo.toml --target-dir novaOS/build/04b-5u
    done
    for target in aarch64-apple-darwin x86_64-apple-darwin; do
        direct rustup run stable rustc --edition 2024 -O --target "$target" \
          novaOS/boot/diagnostic-5i/relire.rs -o "novaOS/build/relire-$target"
    done
)
side=control
make -C "$BASE_OS/novaOS" assemble
pair
mv "$out" "$work/reference"
side=candidate
"$py" -B components/novacoreutils.py assemble "$UTILS" "$out" --revision "$rev" \
    --novafs-repo "$FS" --novasdk-repo "$SDK" --novakernel-repo "$KERNEL"
pair
"$py" -IB "$q/compare.py" "$work/reference" "$out" "$out" "$KERNEL" > "$work/comparison.json"
"$py" -B "$q/audit.py" "$out" "$KERNEL" "$work/comparison.json" > "$work/consumers.json"
cmp "$q/consumers.json" "$work/consumers.json"
```

FR — Le même chemin absolu est réutilisé après déplacement du témoin. Le troisième argument du comparateur est ce chemin d’origine. Il compare les octets au sein de la paire, les listes de dépendances, les contrats et les profils. Examiner séparément les différences historiques 03C et 04A. Elles étaient nulles pour les produits ordinaires au chemin de qualification. Un autre chemin peut modifier les deux côtés. Toute divergence inexpliquée bloque l’acceptation. Le lecteur de preuve consulte seulement le JSON historique à la livraison verrouillée. La production ne dépend pas de cet outil. Pour construire la pointe documentaire, utiliser la [commande Make courante](../README.md) dans une autre destination. Le reçu et l’inventaire documentaire refléteront alors cette pointe.

EN — Both builds use the same absolute path after moving the control aside. Argument three to the comparator is this original path. It checks bytes within the pair, dependency lists, contracts and profiles. Inspect historical 03C and 04A differences separately. They were empty for ordinary outputs at the qualification path. Another path may affect both sides. Unexplained differences block acceptance. The evidence reader only consults historical JSON at the locked release. Production does not depend on that tool. Build the documentation tip using the [current Make recipe](../README.md) in another fresh destination. The receipt and documentation inventory will then reflect that tip.

## Contrats et refus / Contracts and refusals

```sh
"$py" -B components/test_novacoreutils.py "$UTILS" "$work" --novafs "$FS" --novasdk "$SDK" --novakernel "$KERNEL"
"$py" -B "$q/test_assembly.py" "$UTILS" "$FS" "$SDK" "$KERNEL" "$work" > "$work/gates.json"
cmp "$q/gates.json" "$work/gates.json"
"$py" -B "$q/prove_origin.py" "$UTILS" "$FS" "$SDK" "$KERNEL" "$work" --revision "$rev" > "$work/origin.json"
cmp "$q/origin.json" "$work/origin.json"
PATH="/usr/bin:$PATH" "$py" -B "$out/components/check_sdk_registry.py" "$os"
PATH="/usr/bin:$PATH" "$py" -B "$SDK/tools/layout.py" "$out/novaOS" > "$work/layouts.json"
cmp "$SDK/migration/layouts.json" "$work/layouts.json"
df -k "$BUILD"
```

FR — Le magasin incomplet est volontaire, isolé et jetable. Le message Git peut varier selon la version. Vérifier tout écart avant de conclure. Les anciens scripts qui utilisent Git ou modifient les sources sont réservés à leur révision originale. Le script 5U reste inchangé avec son échec rustfmt connu. Ne pas lancer des commandes brutes depuis OS. Pour la compilation indépendante d’un profil autorisé dans l’assemblage, employer `components/novacoreutils.py run --` via Python comme ci-dessus. Cette vérification ne donne aucun droit de démarrage. Archiver les preuves utiles puis retirer uniquement les temporaires vérifiés libres.

EN — The incomplete store is deliberate, isolated and disposable. Git diagnostics may vary by version. Investigate differences before acceptance. Keep old Git-dependent and instrumented scripts at their original revisions. The unchanged 5U script retains its known rustfmt failure. Do not run raw builds from OS. For approved direct builds inside the assembly use Python with `components/novacoreutils.py run --` as above. This check grants no boot authority. Archive needed evidence and remove only your own unused temporary files.
