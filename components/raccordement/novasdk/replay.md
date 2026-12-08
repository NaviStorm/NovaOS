# Reproduction différentielle · Differential replay

Prérequis de la [recette commune](../README.md). Utiliser un dépôt NovaOS complet à la révision examinée. Définir BUILD sous OS-build et UTILS, FS, SDK sur les trois dépôts locaux complets, en chemins absolus. Conserver au moins 30 Gio libres. Le test du registre a besoin des objets Git historiques. Lui donner un index temporaire et l’assemblage comme arbre de lecture. Les deux constructions successives doivent utiliser exactement le même chemin. Le chemin publié de 02C peut différer du vôtre.

Use the [shared prerequisites](../README.en.md), a full NovaOS repository checked out at the reviewed revision, an absolute private BUILD under OS-build and absolute UTILS, FS and SDK repositories. Keep 30 GiB free throughout. The registry test reads historical Git objects through a temporary index against assembled files. Both builds must use the same path. Your path may differ from the 02C reference.

```sh
set -eu
umask 077
: "${BUILD:?}" "${UTILS:?}" "${FS:?}" "${SDK:?}"
os=$(pwd -P)
d=$(mktemp -d "$BUILD/sdk03b.XXXXXXXX")
tools="$os/components/raccordement/novasdk"
py=$(command -v python3)
base=ba398f73d57c37738fabfc0e0f1fae6bbee55532
test "$(git -C "$SDK" rev-parse HEAD)" = df8e59aafca7ca75aa57413f09644721fd7a99ec
test -z "$(git -C "$SDK" status --porcelain)"
export TMPDIR="$d/" NOVAOS_TMPDIR="$d" PYTHONDONTWRITEBYTECODE=1
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 GIT_ALLOW_PROTOCOL=file
unset CARGO_TARGET_DIR RUSTFLAGS CARGO_ENCODED_RUSTFLAGS RUSTC_WRAPPER RUSTC_WORKSPACE_WRAPPER
"$py" -B components/test_novacoreutils.py "$UTILS" "$d" --novafs "$FS" --novasdk "$SDK"
"$py" -B "$tools/test_assembly.py" "$UTILS" "$FS" "$SDK" "$d"
a="$d/assembly"
pair() {
  for arch in aarch64 x86_64
  do
    make -j8 -C "$a/novaOS" ARCH="$arch" kernel
  done
  "$py" -B "$SDK/tools/qualify.py" "$d/kit" --source "$a"
  mv "$d/kit" "$d/${1}kit"
  mv "$a" "$d/$1"
}
git clone --local --no-checkout --no-tags --single-branch "$os" "$d/base"
git -C "$d/base" restore --source="$base" --worktree -- components/novacoreutils.py components/novafs_source.py components/novacoreutils.lock.json components/novafs.lock.json
"$py" -B "$d/base/components/novacoreutils.py" assemble "$UTILS" "$a" --novafs-repo "$FS" --revision "$base"
pair old
make -C novaOS assemble COREUTILS_REPO="$UTILS" NOVAFS_REPO="$FS" NOVASDK_REPO="$SDK" ASSEMBLY="$a"
(
  export GIT_DIR="$(git rev-parse --absolute-git-dir)"
  export GIT_INDEX_FILE="$d/abi.index" GIT_WORK_TREE="$a" GIT_OPTIONAL_LOCKS=0
  git read-tree HEAD
  cd "$a"
  PATH="/usr/bin:$PATH" "$py" -B novaOS/tests/abi_registre.py -v
)
PATH="/usr/bin:$PATH" "$py" -B "$SDK/tools/layout.py" "$a/novaOS" > "$d/layouts.json"
cmp "$SDK/migration/layouts.json" "$d/layouts.json"
pair connected
"$py" -B "$tools/compare.py" "$d/old" "$d/connected" "$d/oldkit" "$d/connectedkit" > "$d/comparison.json"
"$py" -B "$tools/inventory.py" "$d/connected" "$a" > "$d/consumers.json"
```

Le clone temporaire du témoin reste privé et peut donner accès à des objets locaux sans rapport avec le lot. Ne pas le publier. Le comparateur exige l’égalité binaire de chaque paire. Examiner séparément toute différence avec le chemin publié de 02C. Le SHA NovaOS du reçu dépend de la révision rejouée. Conserver les preuves utiles puis retirer uniquement les temporaires créés par ce rejeu.

Keep the temporary baseline clone private because it may expose unrelated local objects. The comparator requires byte equality within each pair. Investigate differences against the published 02C path separately. The receipt records the replayed NovaOS revision. Preserve evidence before removing only this replay’s temporary data.
