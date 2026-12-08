# Rejeu et retour arrière · Replay and rollback

[FR](README.md) · [EN](README.en.md) · [Versions, cache et produits](evidence/comparison.json) · [Contrôles](evidence/checks.json)

### Vérification du candidat / Candidate checks

FR — Partir d’un checkout complet et authentifié du candidat. Fournir `repos` (six dépôts locaux), `build` (OS-build) et les outils du rapport. Utiliser des chemins physiques absolus sans espace ni virgule. NovaShell doit être un checkout propre de la livraison pour les outils de preuve. Prévoir le cache Cargo, CUT pour les tests, les deux cibles Rust natives et Darwin, Apple Clang, Python 3.12+ et les dépendances des tests déjà installées. Réserver 10 Gio de travail en plus des 30 Gio libres. Conserver un seul écrivain.

EN — Start in an authenticated full candidate checkout. Set `repos` to the six local repositories and `build` to OS-build. Use real absolute paths without spaces or commas. Evidence checks require a clean NovaShell release checkout. Prepare the reported tools, cached Cargo inputs, CUT test objects, both bare-metal and Darwin targets, Apple Clang, Python 3.12+ and installed test requirements. Allow 10 GiB of workspace above the 30 GiB free floor. Use one writer.

```sh
set -eu
os=$(pwd -P)
rev=$(git rev-parse HEAD)
base=0a13fe404f891e7ddf6b88e80aa0db30d312ec5e
built=18cbe6530a08a746096eed3d34dbcb39ce42512d
q="$os/components/raccordement/novashell"
p=$(command -v python3)
u="$repos/NovaCoreUtils"
f="$repos/NovaFS"
s="$repos/NovaSDK"
k="$repos/NovaKernel"
d="$repos/NovaDrivers"
h="$repos/NovaShell"
w=$(mktemp -d "$build/shell06b.XXXXXXXX")
export TMPDIR="$w/" NOVAOS_TMPDIR="$w" PYTHONDONTWRITEBYTECODE=1
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 RUSTUP_TOOLCHAIN=stable RUSTUP_AUTO_INSTALL=0
export GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1 GIT_ALLOW_PROTOCOL='' GIT_OPTIONAL_LOCKS=0
unset CARGO_TARGET_DIR RUSTFLAGS CARGO_ENCODED_RUSTFLAGS RUSTC_WRAPPER RUSTC_WORKSPACE_WRAPPER
unset MAKEFLAGS GNUMAKEFLAGS MAKEFILES GIT_DIR GIT_INDEX_FILE GIT_WORK_TREE
test "$(git -C "$h" rev-parse HEAD)" = b9e283e801f67ebc536d7ae235f768375cd03da3
test -z "$(git -C "$h" status --porcelain)"
(cd "$h" && shasum -a 256 -c migration/SHA256SUMS)
shasum -a 256 -c "$q/SHA256SUMS"
"$p" -B components/test_novacoreutils.py "$u" "$w" --novafs "$f" --novasdk "$s" --novakernel "$k" --novadrivers "$d" --novashell "$h"
"$p" -IB "$q/test_export.py" "$w"
"$p" -IB "$q/test_assembly.py" "$u" "$f" "$s" "$k" "$d" "$h" "$w"
"$p" -IB "$q/prove_origin.py" "$u" "$f" "$s" "$k" "$d" "$h" "$w" "$w/final" --revision "$rev"
"$p" -B "$q/verify.py" "$w/final" "$h" "$rev"
PATH="/usr/bin:$PATH" "$p" -B "$w/final/components/check_sdk_registry.py" "$os"
```

FR — Le contrôle final relit les objets du candidat et les preuves. Les commandes suivantes décrivent la comparaison des produits. Elles nécessitent un checkout distinct déjà disponible de la base (`old`) et le même chemin absolu de compilation (`a`) libre dans OS-build. Aucun écrasement. Les archives conservent le chemin de campagne en privé. Sur un autre chemin, comparer deux constructions neuves sur ce chemin et examiner les écarts avant toute conclusion. Le comparateur strict s’arrête si les empreintes historiques divergent.

EN — The final check reads candidate objects and evidence. The following product comparison requires an existing separate baseline checkout (`old`) and the original, currently unused absolute build path (`a`) in OS-build. Never overwrite an assembly. The campaign path is held privately. At another path build both sides there afresh and review differences before drawing conclusions. The strict comparator stops on historical hash drift.

```sh
test "$(git -C "$old" rev-parse HEAD)" = "$base"
test ! -e "$a" && test ! -L "$a" || exit 1
"$p" -B "$old/components/novacoreutils.py" assemble "$u" "$a" --revision "$base" --novafs-repo "$f" --novasdk-repo "$s" --novakernel-repo "$k" --novadrivers-repo "$d"
PATH="/usr/bin:$PATH" "$p" -B "$a/components/check_sdk_registry.py" "$old"
"$p" -IB "$q/readers.py" "$a" > "$w/readers.before"
mv "$a" "$w/reference"
"$p" -IB "$q/prove_origin.py" "$u" "$f" "$s" "$k" "$d" "$h" "$w" "$a" --revision "$built"
"$p" -IB "$q/readers.py" "$a" > "$w/readers.after"
cmp "$w/readers.before" "$w/readers.after"
mkdir -p "$a/novaOS/build/host06"
for arch in aarch64 x86_64
do
  make -j8 -C "$a/novaOS" ARCH="$arch" kernel
  dest="$a/novaOS/build/host06/$arch-vi_memoire"
  "$p" -B "$a/components/novacoreutils.py" run -- sh -c 'cd novaOS && exec "$@"' sh rustup run stable rustc --edition 2024 -O --test --target "$arch-apple-darwin" --emit="link,dep-info=$dest.d" tests/vi_memoire.rs -o "$dest"
done
"$p" -IB "$q/compare.py" "$w/reference" "$a" "$h" "$os" > "$w/comparison.json"
"$p" -B "$q/inventory.py" "$h" "$w/comparison.json" "$w/readers.after" "$a" > "$w/consumers.json"
```

FR — Les comparaisons historiques utilisent les helpers 06A uniquement pour relire les preuves. Le contrôle `run` de la base vérifie cinq fournisseurs. Le contrôle raccordé en vérifie six. Les libellés de refus peuvent varier avec Git et le système de fichiers. Vérifier les résultats et les processus avant de nettoyer uniquement les temporaires créés ici. Ne jamais remplacer les références historiques par les résultats du rejeu.

EN — Historical comparisons use 06A helpers for evidence only. The baseline gate checks five providers and the connected gate checks six. Refusal messages may depend on Git and filesystem behavior. Verify results and process dependencies before cleaning only these temporary outputs. Preserve the original records separately.

### Retour arrière / Rollback

FR — Avant intégration, laisser main intact et reconstruire à la base avec ses cinq verrous et ses propres commandes. Isoler l’assemblage à six fournisseurs. Après une éventuelle intégration autorisée, préparer en revue les inverses des commits 06B du plus récent au plus ancien et requalifier. Conserver branche, historiques, preuves, notices et travaux privés. Pour récupérer une copie, restituer son blob et son mode depuis la base ou la livraison en espace privé distinct, puis comparer au verrou avant toute utilisation. Ne jamais superposer un état suspendu.

EN — Before integration leave main untouched and rebuild the baseline using its own five locks and instructions. Keep the six-provider output separate. After any approved integration, propose inverse commits in reverse order for review and requalify. Retain the branch, history, evidence, notices and private work. To recover a copy, restore its blob and mode from the baseline or supplier into a fresh private location and check the lock before use. Never overwrite suspended work.
