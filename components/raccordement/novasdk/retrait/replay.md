# Rejeu ciblé / Targeted replay

Partir d’un dépôt NovaOS complet et propre à la révision examinée. Définir quatre chemins absolus, BUILD sous OS-build, UTILS, FS et SDK vers les trois dépôts Foundation locaux. RESTORED désigne une restauration indépendante du dépôt SDK. Utiliser un répertoire privé sans espaces ni virgules, sans écrivain concurrent et garder au moins 30 Gio libres. Les outils du dépôt SDK sont exécutés directement pour qualifier les témoins. Vérifier ce checkout propre, y compris les outils, avant de les lancer. L’import de production lit exclusivement les objets Git.

Start at the reviewed revision in a clean full NovaOS repository. Set absolute BUILD under OS-build, UTILS, FS and SDK to local Foundation repositories and RESTORED to an independent SDK restore. Keep the directory private, free of spaces, commas and concurrent writers, with at least 30 GiB free. Check the SDK checkout used for witness tools. Production import only reads pinned Git objects. Use the [offline prerequisites](../../README.en.md), Python 3.12+ (tested 3.15.2), stable Rust 1.99.1, both bare-metal targets, cached dependencies, CUT objects for the optional import test and Apple Clang 21 for registry checks.

## Conservation / Recovery

Sur le support indépendant autorisé et identifié, vérifier le SHA-256 chiffré du [reçu](recovery.json). Déchiffrer en privé vers un fichier neuf, sans exposer la clé. Vérifier le SHA-256 clair avant restauration. / Verify the authorized independent volume and encrypted digest in the [receipt](recovery.json). Decrypt privately to a new file, keep the key local and check the plaintext digest. Use a new destination. The full catalog is in [files.json](files.json).

```sh
set -eu
umask 077
: "${BUILD:?}" "${ENCRYPTED:?}"
safe=$(mktemp -d "$BUILD/sdk-restore.XXXXXXXX")
test "$(shasum -a 256 "$ENCRYPTED" | cut -d' ' -f1)" = 2554e4c6e541621181d050f0b93e9dfc12a1a1a84cd02ef189a177d3fad1628f
gpg --output "$safe/sdk.bundle" --decrypt "$ENCRYPTED"
test "$(shasum -a 256 "$safe/sdk.bundle" | cut -d' ' -f1)" = fcb7382d784fddcb211d8eff376b8ebe7a95387b0cbf612e256359da04838373
RESTORED="$safe/sdk.git"
git clone --bare "$safe/sdk.bundle" "$RESTORED"
git -C "$RESTORED" bundle verify "$safe/sdk.bundle"
git -C "$RESTORED" fsck --full --strict
test "$(git -C "$RESTORED" rev-parse refs/heads/main)" = df8e59aafca7ca75aa57413f09644721fd7a99ec
```

Le contrôle préalable `audit.py "$RESTORED" --before` correspond au commit 072e5e82, avant retrait. Le contrôle ci-dessous vérifie le même historique et les octets restaurés après retrait. / The pre-removal mode belongs to 072e5e82. The following post-removal check also compares the restored bytes.

## Construction et contrôles / Build and checks

```sh
set -eu
umask 077
: "${BUILD:?}" "${UTILS:?}" "${FS:?}" "${SDK:?}" "${RESTORED:?}"
os=$(pwd -P)
py=$(command -v python3)
base=ee372d682aa18fe2322f0659c8d142e2ecc3adb9
tip=$(git rev-parse HEAD)
n="$os/components/raccordement/novasdk"
j="$n/retrait"
d=$(mktemp -d "$BUILD/sdk03c.XXXXXXXX")
a="$d/assembly"
export TMPDIR="$d/" NOVAOS_TMPDIR="$d" PYTHONDONTWRITEBYTECODE=1
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 GIT_ALLOW_PROTOCOL=file
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1
export NOVA_REGISTRY_PATH="/usr/bin:$PATH"
unset CARGO_TARGET_DIR RUSTFLAGS CARGO_ENCODED_RUSTFLAGS RUSTC_WRAPPER RUSTC_WORKSPACE_WRAPPER
test "$(git -C "$SDK" rev-parse HEAD)" = df8e59aafca7ca75aa57413f09644721fd7a99ec
test -z "$(git -C "$SDK" status --porcelain --ignored -- tools migration)"
shasum -a 256 -c "$j/SHA256SUMS"
"$py" -B "$j/links.py" > "$d/links.json"
cmp "$j/links.json" "$d/links.json"
"$py" -B components/test_novacoreutils.py "$UTILS" "$d" --novafs "$FS" --novasdk "$SDK"
"$py" -B "$n/test_assembly.py" "$UTILS" "$FS" "$SDK" "$d"
pair() {
  "$py" -B components/novacoreutils.py assemble "$UTILS" "$a" --revision "$2" --novafs-repo "$FS" --novasdk-repo "$SDK"
  make -j8 -C "$a/novaOS" sources-check abi-check
  if test "$1" = new; then
    "$py" -B "$j/audit.py" "$RESTORED" --assembly "$a"
    PATH="$NOVA_REGISTRY_PATH" "$py" -B "$a/components/check_sdk_registry.py" "$os"
    PATH="$NOVA_REGISTRY_PATH" "$py" -B "$SDK/tools/layout.py" "$a/novaOS" > "$d/layouts.json"
    cmp "$SDK/migration/layouts.json" "$d/layouts.json"
    (cd "$a" && "$py" -B novaOS/tests/exemple_api_publique.py)
  fi
  for arch in aarch64 x86_64; do
    make -j8 -C "$a/novaOS" ARCH="$arch" kernel
  done
  "$py" -B "$SDK/tools/qualify.py" "$d/kit" --source "$a"
  "$py" -B "$n/inventory.py" "$a" "$a" --revision "$2" > "$d/$1.json"
  mv "$d/kit" "$d/${1}kit"
  mv "$a" "$d/$1"
}
pair old "$base"
pair new "$tip"
"$py" -B "$n/compare.py" --integrated "$d/old" "$d/new" "$d/oldkit" "$d/newkit" > "$d/comparison.json"
```

Comparer chaque paire au même chemin. Le reçu change avec la révision. Examiner séparément les écarts avec le chemin publié et les tables de dépendances. Vérifier les manifestes des lots précédents à leurs propres révisions, notamment [03B](https://github.com/NaviStorm/NovaOS/tree/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/components/raccordement/novasdk). / Compare each pair at the same path. The receipt changes with the revision. Investigate any cross-path differences and compare dependency lists. Check previous manifests at their own revisions.

## Archive 0.2.0

Dans un export distinct, vérifier uniquement. Ne jamais republier. / Verify only in a separate export. Never reissue.

```sh
set -eu
mkdir "$d/release"
git archive --output="$d/release.tar" 0d5808c80bdc948f298d3a8e308954b110fbab3f -- distribution/sdk distribution/scripts/sdk_rust.py novaOS/LICENSE novaOS/docs/sdk-rust-v0.20.0.md novaOS/libs/nova-system novaOS/tests/external-threads novaOS/abi novaOS/user/novafs/service.ld novaOS/user/gate.rs novaOS/user/storage
tar -xf "$d/release.tar" -C "$d/release"
(cd "$d/release" && "$py" -B distribution/scripts/sdk_rust.py --check)
cmp "$d/release/distribution/sdk/nova-system-0.2.0.tar.gz" distribution/sdk/nova-system-0.2.0.tar.gz
```

Conserver les reçus, résultats et empreintes utiles avant retrait des seuls temporaires du rejeu après contrôle des dépendances. / Keep receipts, results and hashes before removing only unused replay intermediates.
