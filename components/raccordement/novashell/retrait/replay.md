# Rejeu et retour arrière · Replay and rollback

[FR](README.md) · [EN](README.en.md) · [Index](index.md) · [Restitution / Restore](restoration.json) · [Manifeste / Manifest](SHA256SUMS)

## Préparation / Setup

FR — Utiliser deux checkouts authentifiés déjà disponibles de NovaOS, le candidat dans le répertoire courant et 06B dans `old`. Fournir `repos` pour les fournisseurs locaux, `build` pour OS-build et `encrypted` pour le bundle de livraison chiffré du SSD indépendant vérifié. Contrôler le montage, la chaîne de sauvegarde et les empreintes attendues par un canal indépendant. Garder la clé sur le Mac. Aucun téléchargement, remplacement ou restauration dans un dépôt existant. Prévoir 10 Gio en plus de la réserve de 30 Gio. Chemins physiques absolus sans espace ni virgule. Utiliser Python 3.12+, Apple Clang, les outils de 06B, les objets CUT et le cache Cargo qualifié.

EN — Use existing authenticated NovaOS checkouts for the candidate in the current directory and 06B in `old`. Set `repos` for local providers, `build` for OS-build and `encrypted` for the release bundle on verified independent storage. Independently check the mount, backup chain and expected hashes. Keep the key on the Mac. No download, overwrite or restore into an existing repository. Allow 10 GiB above the 30 GiB reserve. Use canonical absolute paths without spaces or commas, Python 3.12+, Apple Clang, the 06B tools, CUT objects and the qualified Cargo cache.

```sh
set -eu
umask 077
os=$(pwd -P)
rev=$(git rev-parse HEAD)
base=1311086c7189b156b9ad3d6402cd023a43f6548c
delivery=b9e283e801f67ebc536d7ae235f768375cd03da3
q="$os/components/raccordement/novashell"
r="$q/retrait"
p=$(command -v python3)
test "$(git -C "$old" rev-parse HEAD)" = "$base"
shasum -a 256 -c "$r/SHA256SUMS"
w=$(mktemp -d "$build/shell06c.XXXXXXXX")
export TMPDIR="$w/" NOVAOS_TMPDIR="$w" PYTHONDONTWRITEBYTECODE=1
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 RUSTUP_TOOLCHAIN=stable RUSTUP_AUTO_INSTALL=0
export GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1 GIT_ALLOW_PROTOCOL='' GIT_OPTIONAL_LOCKS=0
unset CARGO_TARGET_DIR RUSTFLAGS CARGO_ENCODED_RUSTFLAGS RUSTC_WRAPPER RUSTC_WORKSPACE_WRAPPER RUSTC
unset MAKEFLAGS GNUMAKEFLAGS MAKEFILES GIT_DIR GIT_INDEX_FILE GIT_WORK_TREE
unset GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_OBJECT_DIRECTORY GIT_COMMON_DIR
u="$repos/NovaCoreUtils"
f="$repos/NovaFS"
s="$repos/NovaSDK"
k="$repos/NovaKernel"
d="$repos/NovaDrivers"
h="$w/restored"
check_hash() {
  want=$("$p" -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])' "$r/restoration.json" "$1")
  got=$(shasum -a 256 "$2" | cut -d ' ' -f1)
  test "$want" = "$got"
}
check_hash encrypted_sha256 "$encrypted"
gpg --no-symkey-cache --output "$w/release.bundle" --decrypt "$encrypted"
check_hash bundle_sha256 "$w/release.bundle"
git init -q --template= -b main "$h"
git -C "$h" bundle verify "$w/release.bundle"
git -C "$h" bundle unbundle "$w/release.bundle" > "$w/heads"
grep -Fx "$delivery refs/heads/main" "$w/heads"
git -C "$h" switch -c main "$delivery"
test ! -e "$h/.git/objects/info/alternates"
test -z "$(git -C "$h" remote)"
git -C "$h" fsck --full --strict
test "$(git -C "$h" rev-parse HEAD^{tree})" = ae36b0aa131427fbfd558661911c1f63c4b4f397
test "$(git -C "$h" rev-parse de3276825dab515996b5da8b08866e06de646c7a^{tree})" = f268d72b64eff4ed613eea4f07f7b0c1d12c8e76
check_hash manifest "$h/migration/SHA256SUMS"
(cd "$h" && shasum -a 256 -c migration/SHA256SUMS)
"$p" -B "$r/audit.py" "$h" > "$w/decisions.json"
cmp "$r/decisions.json" "$w/decisions.json"
```

## Comparaison / Comparison

FR — L’assemblage doit utiliser le même chemin successivement. Définir `a` sur un emplacement libre de OS-build, hors de `w`, sur le même volume. Pour revendiquer l’identité binaire historique, reprendre exactement le chemin privé de campagne. Ailleurs, ces commandes comparent les entrées. Toute différence de contexte impose de réexaminer les produits concernés. Le premier assemblage utilise 06B. Le second exclut physiquement les 40 blobs de la copie Git temporaire de NovaOS. Le registre consulte le dépôt complet en lecture et utilise un index privé.

EN — Use the same path sequentially. Set `a` to an unused path under OS-build outside `w` on the same volume. Historical binary identity requires the exact private campaign path. Elsewhere these commands compare inputs. Reassess affected outputs on any relevant context change. The first assembly uses 06B. The second physically excludes all 40 blobs from a disposable NovaOS object store. The registry reads full history through a private index.

```sh
test ! -e "$a" && test ! -L "$a" || exit 1
"$p" -B "$old/components/novacoreutils.py" assemble "$u" "$a" --revision "$base" --novafs-repo "$f" --novasdk-repo "$s" --novakernel-repo "$k" --novadrivers-repo "$d" --novashell-repo "$h"
PATH="/usr/bin:$PATH" "$p" -B "$a/components/check_sdk_registry.py" "$old"
mv "$a" "$w/reference"
"$p" -IB "$q/prove_origin.py" "$u" "$f" "$s" "$k" "$d" "$h" "$w" "$a" --revision "$rev"
PATH="/usr/bin:$PATH" "$p" -B "$a/components/check_sdk_registry.py" "$os"
"$p" -B "$r/verify_tip.py" "$a" "$w/reference" "$h" "$f" "$rev"
"$p" -B "$r/test_withdrawal.py" "$rev" "$u" "$f" "$s" "$k" "$d" "$h" "$w"
"$p" -IB "$q/test_assembly.py" "$u" "$f" "$s" "$k" "$d" "$h" "$w"
"$p" -B components/test_novacoreutils.py "$u" "$w" --novafs "$f" --novasdk "$s" --novakernel "$k" --novadrivers "$d" --novashell "$h"
"$p" -IB "$q/test_export.py" "$w"
```

FR — Les anciennes preuves se vérifient avec leurs scripts à leur révision. Le [rejeu 06B](https://github.com/NaviStorm/NovaOS/blob/1311086c7189b156b9ad3d6402cd023a43f6548c/components/raccordement/novashell/replay.md) documente les options exactes. Les sentinelles signalent le passage de la barrière avant outil sans lancer les produits. Après contrôle et archivage, vérifier les processus et retirer uniquement les temporaires de ce rejeu, y compris le bundle déchiffré.

EN — Verify old records with their own scripts at the recorded revisions. The [06B replay](https://github.com/NaviStorm/NovaOS/blob/1311086c7189b156b9ad3d6402cd023a43f6548c/components/raccordement/novashell/replay.md) gives exact options. Tool stubs establish gate traversal without running products. After verification and archival, check processes and remove only this replay’s temporary data, including the decrypted bundle.

## Retour arrière / Rollback

FR — Avant intégration, conserver main et reconstruire à 06B dans un emplacement neuf. Pour retrouver un fichier, vérifier le blob, son mode et son empreinte dans le dépôt restauré et à la révision 06B. Pour annuler le retrait après décision MOE, préparer sur une branche de revue les inverses successifs des seuls commits 06C, du plus récent au plus ancien. L’inverse de `2eb9863b8979cb98a51bae9deb0051ea1bb3d0d5` restitue exactement les 40 copies. Revérifier les six verrous, l’assemblage et le registre. Aucun écrasement des arbres suspendus, aucune réécriture de l’historique.

EN — Before integration leave main unchanged and rebuild 06B in a fresh location. Recover individual files by checking blob, mode and digest against both the restored provider and 06B. If approved, propose inverse commits for 06C only, newest first, on a review branch. Reversing `2eb9863b8979cb98a51bae9deb0051ea1bb3d0d5` restores exactly the 40 copies. Recheck all six locks, assembly and registry. Preserve suspended trees and existing history.
