# Reproduction et retour arrière / Reproduction and rollback

À la racine du dépôt Git complet de cette revue, définir BUILD (parent privé existant sous OS-build), UTILS et FS (chemins absolus des deux dépôts locaux). Utiliser un cache Cargo complet, Python 3.12+, Rust stable 1.99.1 et les quatre cibles du [guide](../../README.md). Maintenir 30 Gio libres. Les empreintes de certains exécutables dépendent du chemin absolu. Comparer les deux constructions au même chemin. Les valeurs publiées ont été obtenues au chemin de 02B.

Run at this review revision in a full Git checkout. Set BUILD to an existing private parent in OS-build, UTILS and FS to absolute local repository paths. Supply the offline Cargo cache, Python 3.12+, stable Rust 1.99.1 and the four [targets](../reproduce.md). Keep 30 GiB free. Some hashes depend on the absolute path. Compare both builds at one path. Published hashes used the 02B path.

```sh
set -eu
: "${BUILD:?}" "${UTILS:?}" "${FS:?}"
old=5216a8008ffb96a18d2df03f228acb9d10bd2bce
new=0e6d9732cee4949d39a4d89cb0662e715ead4147
tools="$PWD/components/raccordement/novafs"
work=$(mktemp -d "$BUILD/verify02c.XXXXXXXX")
export TMPDIR="$work/" NOVAOS_TMPDIR="$work" PYTHONDONTWRITEBYTECODE=1
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0
unset CARGO_TARGET_DIR RUSTFLAGS CARGO_ENCODED_RUSTFLAGS RUSTC_WRAPPER RUSTC_WORKSPACE_WRAPPER
git ls-tree -r "$new" > "$work/retained-at-removal.txt"
git diff --name-status "$new^" "$new" > "$work/removed.txt"
python3 -B "$tools/retrait/verify.py"
python3 -B novaOS/scripts/controle_api_publiques.py
python3 -B components/test_novacoreutils.py "$UTILS" "$work" --novafs "$FS"
build_pair() {
  python3 -B components/novacoreutils.py assemble "$UTILS" "$work/assembly" --novafs-repo "$FS" --revision "$1"
  make -j8 -C "$work/assembly/novaOS" sources-check abi-check
  for arch in aarch64 x86_64
  do
    make -j8 -C "$work/assembly/novaOS" ARCH="$arch" kernel
    (cd "$work/assembly/novaFS" && NOVAFS_TARGET="$arch-apple-darwin" ./lab/run build --offline --bins)
  done
  for isa in aarch64-unknown-none-softfloat x86_64-unknown-none
  do
    python3 -B "$work/assembly/novaOS/scripts/licences_service.py" "$isa" "$work/$1-$isa"
    tail -n +2 "$work/$1-$isa" > "$work/$1-$isa.body"
  done
}
build_pair "$old"
mv "$work/assembly" "$work/reference"
build_pair "$new"
for isa in aarch64-unknown-none-softfloat x86_64-unknown-none
do
  cmp "$work/$old-$isa.body" "$work/$new-$isa.body"
done
python3 -B "$tools/compare.py" "$work/reference" "$work/assembly"
python3 -B "$tools/interfaces.py" "$work/assembly" "$work/isolated"
python3 -B "$work/assembly/novaOS/tests/novafs_t4/test_evidence.py"
```

Le contrôle documentaire complet facultatif `python3 -B novaOS/scripts/inventaire_externe/reference_api.py verify` reproduit le défaut de tri préexistant. Les commandes précédentes ne lancent aucune VM. Après conservation des résultats, retirer uniquement le répertoire temporaire créé pour cette exécution, après contrôle des consommateurs.

The optional full manual check above reproduces the pre-existing ordering error. No VM is required. After retaining results and checking consumers, dispose only of the temporary directory created by this run.

## Restauration isolée / Isolated recovery

Avec les variables précédentes, reconstituer la source exacte hors du dépôt. Ne jamais extraire sur le cache conservé. Pour un banc ancien, copier son contexte dans un espace distinct sans suivre les liens, puis raccorder **uniquement la copie** à l’arbre de la révision exigée par le banc. Si cette révision diffère de 02B, reprendre ses propres empreintes et témoins. Les reçus de construction actuels ne qualifient pas un rejeu historique.

Use the variables above to recover the exact tree outside the checkout. Never extract over the retained cache. For a legacy fixture, copy its context without following links and reconnect **only the copy** to the revision that fixture requires. Use its own hashes and witnesses if different. Current build receipts do not qualify historical replays.

```sh
restore=$(mktemp -d "$BUILD/restore02c.XXXXXXXX")
test "$(git rev-parse "$old:novaFS")" = 0abbc21df1c355a1b0fc1c17198bd59eab0a7587
git archive --format=tar -o "$restore/source.tar" "$old" novaFS
tar -xf "$restore/source.tar" -C "$restore"
python3 -B - "$restore/novaFS" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0, "components")
import novafs_source as fs
fs.check(Path(sys.argv[1]), fs.pin())
PY
```

Pour revenir à la construction 02B immédiatement, fournir `$old` à l’assembleur avec une destination neuve. Pour rétablir les fichiers suivis après arbitrage, vérifier un état propre sans collision, puis proposer l’inversion des commits 02C du plus récent au plus ancien par `git revert` en revue. Pour le seul retrait, le commit à inverser est `$new`. Vérifier l’arbre restauré, réconcilier la documentation et requalifier le raccordement. Aucun déplacement de main ni réécriture nécessaire.

For immediate 02B builds, pass `$old` and a fresh destination to the assembler. For a tracked rollback after approval, check for a clean, collision-free checkout and propose reverting 02C commits newest first in review. Revert `$new` alone for the files only. Verify the restored tree, reconcile documentation and repeat the integration checks. Preserve main and existing history.
