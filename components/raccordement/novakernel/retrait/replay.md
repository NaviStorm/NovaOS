# Rejeu et restauration / Replay and recovery

[FR](README.md) · [EN](README.en.md) · [Commandes / Commands](commands.md)

FR — Utiliser une révision revue contenant ce dossier, l’historique complet local et les quatre dépôts Foundation. BASE_OS désigne une copie isolée existante à la pointe 04B. RESTORED désigne la restauration isolée de la livraison Kernel. Les chemins doivent être physiques, absolus et compatibles avec les outils de liaison. Prévoir le cache Cargo, les cibles nues, UEFI et Darwin, Apple Clang et les versions de [checks.json](checks.json). Réserver au moins 30 Gio au-delà du pic. Un seul écrivain. Aucune commande ne démarre une VM.

EN — Use a reviewed revision containing this directory, complete local history and all four Foundation repositories. BASE_OS is an existing isolated checkout at the 04B tip. RESTORED is the separately restored Kernel release. Use physical absolute paths suitable for the linker. Provide the Cargo cache, bare, UEFI and Darwin targets, Apple Clang and [recorded tools](checks.json). Keep at least 30 GiB free beyond peak usage. Use one writer. No VM is started.

## Restauration privée / Private recovery

FR — Identifier le SSD indépendant par son UUID et son montage. Vérifier les trois empreintes du manifeste privé puis les empreintes chiffrée et claire du bundle indiquées dans [recovery.json](recovery.json). Déchiffrer uniquement le bundle dans un dossier privé neuf via la procédure de garde 04A. Garder la clé sur le Mac. Dans les commandes suivantes BUNDLE est ce fichier clair et RESTORED une destination encore absente. Ne jamais écraser une copie personnelle.

EN — Match the independent SSD by UUID and mount. Verify all three private manifest digests, then the encrypted and plaintext bundle hashes in [recovery.json](recovery.json). Decrypt only the bundle in a fresh private directory using the 04A custody procedure. Keep the key on the Mac. BUNDLE below is the plaintext file and RESTORED must be absent. Never overwrite personal work.

```sh
set -eu
umask 077
: "${BUNDLE:?}" "${RESTORED:?}"
test ! -e "$RESTORED" && test ! -L "$RESTORED" || exit 1
test "$(shasum -a 256 "$BUNDLE" | cut -d' ' -f1)" = d13e008ffb9c3d4f2c29525949dc7a2363ff60bd24773e5bb7fc861e28d363bb
git clone --no-local --no-tags --branch main "$BUNDLE" "$RESTORED"
git -C "$RESTORED" bundle verify "$BUNDLE"
git -C "$RESTORED" fsck --full --strict
test "$(git -C "$RESTORED" rev-parse HEAD)" = f3efc891e01352b49225941d15b74cb28be73910
(cd "$RESTORED" && shasum -a 256 -c migration/SHA256SUMS)
```

## Comparaison / Comparison

FR — Lancer depuis la racine de la branche revue. BUILD est OS-build. Conserver un chemin identique pour les deux constructions. Le bloc de [commands.md](commands.md) est la recette commune à relire avant exécution. Le témoin utilise son propre vérificateur. Le second assemblage désigne explicitement la révision mesurée. À un autre chemin, examiner les différences avec les empreintes publiées séparément de l’égalité de la paire. La moindre différence inexpliquée bloque l’acceptation.

EN — Run at the reviewed repository root. BUILD is OS-build. Use one identical path for both builds. Review the shared [commands.md](commands.md) block before executing it. The control uses its own verifier. The second assembly selects the measured revision explicitly. At another path examine differences from published hashes separately from pair equality. Any unexplained difference blocks acceptance.

```sh
set -eu
umask 077
: "${BASE_OS:?}" "${BUILD:?}" "${UTILS:?}" "${FS:?}" "${SDK:?}" "${KERNEL:?}" "${RESTORED:?}"
os=$(pwd -P)
q="$os/components/raccordement/novakernel"
r="$q/retrait"
py=$(command -v python3)
base=05f1e7351da45de46abeb91574fc68f985ae815c
rev=6d8cd83f5317b04e6680f3cddabcf989c78ad764
test "$(git -C "$BASE_OS" rev-parse HEAD)" = "$base"
test "$(git -C "$SDK" rev-parse HEAD)" = df8e59aafca7ca75aa57413f09644721fd7a99ec
shasum -a 256 -c "$r/SHA256SUMS"
df -k "$BUILD"
work=$(mktemp -d "$BUILD/kernel04c.XXXXXXXX")
out="$work/assembly"
export TMPDIR="$work/" NOVAOS_TMPDIR="$work" PYTHONDONTWRITEBYTECODE=1
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1
export COREUTILS_REPO="$UTILS" NOVAFS_REPO="$FS" NOVASDK_REPO="$SDK" NOVAKERNEL_REPO="$KERNEL" ASSEMBLY="$out"
unset MAKEFLAGS GNUMAKEFLAGS MAKEFILES CARGO_TARGET_DIR RUSTFLAGS CARGO_ENCODED_RUSTFLAGS
unset RUSTC_WRAPPER RUSTC_WORKSPACE_WRAPPER RUSTC
sed -n '/^```sh$/,/^```$/{ /^`/d; p; }' "$r/commands.md" > "$work/build.sh"
test -s "$work/build.sh"
make -j8 -C "$BASE_OS/novaOS" assemble
(cd "$out" && sh "$work/build.sh")
mv "$out" "$work/control"
"$py" -B components/novacoreutils.py assemble "$UTILS" "$out" --revision "$rev" \
    --novafs-repo "$FS" --novasdk-repo "$SDK" --novakernel-repo "$KERNEL"
(cd "$out" && sh "$work/build.sh")
"$py" -B "$r/products.py" "$work/control" "$out" "$out" > "$work/comparison.json"
"$py" -B "$r/decisions.py" "$out" "$KERNEL" "$RESTORED" > "$work/files.json"
cmp "$work/files.json" "$r/files.json"
"$py" -B "$r/navigation.py"
PATH="/usr/bin:$PATH" "$py" -B "$out/components/check_sdk_registry.py" "$os"
PATH="/usr/bin:$PATH" "$py" -B "$SDK/tools/layout.py" "$out/novaOS" > "$work/layouts.json"
cmp "$work/layouts.json" "$q/layouts.json"
"$py" -B components/test_novacoreutils.py "$UTILS" "$work" --novafs "$FS" --novasdk "$SDK" --novakernel "$KERNEL"
"$py" -B "$q/test_assembly.py" "$UTILS" "$FS" "$SDK" "$KERNEL" "$work" > "$work/gates.json"
cmp "$work/gates.json" "$q/gates.json"
"$py" -B "$r/shared.py" "$UTILS" "$FS" "$SDK" "$KERNEL" "$work" > "$work/shared.json"
cmp "$work/shared.json" "$r/shared.json"
df -k "$BUILD"
```

FR — Le test partagé construit sa propre copie jetable. Les commandes y sont interceptées avant tout compilateur. Les diagnostics Git des objets volontairement manquants sont attendus. Pour la pointe de rapport, refaire l’assemblage sans `--revision` dans une destination neuve. Vérifier les quatre projections, le registre et les écarts avec le candidat compilé. Seuls le reçu, sa somme et les compléments de rapport ou de preuve sont attendus. Préserver les preuves, vérifier leurs empreintes et les dépendances avant de retirer les temporaires privés.

EN — The shared test creates a disposable assembly. Sentinels intercept tool calls before compilation. Git diagnostics for intentionally missing objects are expected. For the report tip, repeat assembly without `--revision` in a fresh destination. Check all four projections, registry and differences from the compiled candidate. Expect only the receipt, its digest and report or evidence additions to differ. Preserve evidence and check hashes and dependencies before removing private intermediates.

```sh
final="$work/final"
"$py" -B components/novacoreutils.py assemble "$UTILS" "$final" --novafs-repo "$FS" --novasdk-repo "$SDK" --novakernel-repo "$KERNEL"
"$py" -B "$r/verify_tip.py" "$out" "$final"
PATH="/usr/bin:$PATH" "$py" -B "$final/components/check_sdk_registry.py" "$os"
```
