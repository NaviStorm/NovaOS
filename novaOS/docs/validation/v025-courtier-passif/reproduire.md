# Reproduction locale · Local reproduction

Depuis OS sur la révision publiée, avec les outils du [banc existant](../v025-courtier-ethernet/reproduire.md). Utiliser un répertoire de sortie neuf. L'archive Limine 10.8.5 et le Python du banc sont fournis localement par `ARCHIVE_LIMINE` et `LAB`. Maintenir 30 Gio libres. Aucune VM ni écriture de support dans cette recette.

From OS at the published revision with the [existing lab tools](../v025-courtier-ethernet/reproduire.md). Use fresh output. Set `ARCHIVE_LIMINE` and `LAB` to the local Limine 10.8.5 archive and lab Python. Keep 30 GiB free. This recipe starts no VM and writes no device.

## Relecture seule · Offline replay

```sh
set -eu
umask 077
export PYTHONDONTWRITEBYTECODE=1
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
SRC=abd6ed0639f36eca99e6272cb21b9a8ff5b7a616
PASS=novaOS/docs/validation/v025-courtier-passif
NEW=novaOS/docs/validation/v025-courtier-ethernet
A=novaOS/boot/preparation-a8
T=novaOS/tests/vtd_natif
D=novaOS/docs/validation/v025-r05-msi
P="$(cd ../OS-build && pwd -P)"
OUT="$P/courtier-passif-abd6ed06"
test "$(git rev-parse "$SRC^{tree}")" = bfe15a1c0b1a6818d3d38305e5671287116ba331
git diff --exit-code 4cd3817e "$SRC" -- novaOS ':(exclude)novaOS/docs'
(cd "$PASS" && shasum -a 256 -c SHA256SUMS)
(cd "$NEW" && shasum -a 256 -c SHA256SUMS)
python3 -B "$NEW/controle.py"
python3 -B novaOS/tests/ethernet_pci/test_premier_echange.py
(cd novaOS && python3 -B scripts/generate_abi.py --check)
image=../OS-archives/v025-courtier-passif/novaos-passif.img
python3 -B "$PASS/verifier.py" "$image" | cmp - "$PASS/controle.json"
```

## Double construction facultative · Optional independent builds

Même shell. Les commandes suivantes reproduisent les contrôles décisifs. La comparaison de pile porte sur la mesure du prologue. Les empreintes des exécutables de travail et de livraison restent séparées. La branche publiée ajoute uniquement le dossier de preuves aux sources utilisées.

Same shell. These commands reproduce the deciding checks. Compare the measured stack frame separately from the working and shipped ELF hashes. The published revision adds evidence only to the sources used.

```sh
: "${LAB:?}" "${ARCHIVE_LIMINE:?}"
git diff --exit-code "$SRC" -- novaOS ':(exclude)novaOS/docs'
test ! -e "$OUT"
mkdir -m 700 "$OUT"
for n in a b;do
 test "$(df -k "$P" | awk 'END {print $4}')" -gt 44040192
 dir="$OUT/$n"
 mkdir -m 700 "$dir"
 sh "$A/chargeur.sh" "$ARCHIVE_LIMINE" "$dir/limine" --novalogs-usb >"$dir/limine.log" 2>&1
 python3 -B "$A/candidat.py" "$dir/diagnostic" "$dir/limine" --photo-decodeurs >"$dir/candidat.log" 2>&1
 python3 -B novaOS/boot/collecte-pci/verifier_pile.py "$dir/diagnostic/cargo/x86_64-unknown-none/release/novaos" >"$dir/pile.txt"
 "$LAB" -B - "$dir" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, 'novaOS/boot/novalogs')
from q35 import construire
p=Path(sys.argv[1])
print(construire(p/'novaos-passif.img', p/'diagnostic/stage', 4_005_560_320))
PY
 (cd "$dir";shasum -a 256 novaos-passif.img diagnostic/stage/* > empreintes.txt;cat empreintes.txt)
done
cmp "$OUT/a/empreintes.txt" "$OUT/b/empreintes.txt"
cmp "$OUT/a/novaos-passif.img" "$OUT/b/novaos-passif.img"
diff -qr "$OUT/a/diagnostic/stage" "$OUT/b/diagnostic/stage"
cmp "$OUT/a/pile.txt" "$OUT/b/pile.txt"

cmp "$OUT/a/novaos-passif.img" "$OUT/b/novaos-passif.img"
for n in a b; do
 dir="$OUT/$n"
 elf="$dir/diagnostic/cargo/x86_64-unknown-none/release/novaos"
 llvm-objcopy --strip-all --keep-symbol=nova_start --keep-symbol=nova_a8_terminal --keep-symbol=nova_a8_identifier_pilote "$elf" "$dir/relue.elf"
 cmp "$dir/relue.elf" "$dir/diagnostic/stage/NOVAOS.ELF"
 shasum -a 256 "$dir/relue.elf"
 test "$(cut -d' ' -f2- "$dir/pile.txt")" = "$(cut -d' ' -f2- "$NEW/pile.txt")"
done
cmp "$OUT/a/diagnostic/cargo/x86_64-unknown-none/release/novaos" "$OUT/b/diagnostic/cargo/x86_64-unknown-none/release/novaos"
python3 -B "$PASS/verifier.py" "$OUT/b/novaos-passif.img" >"$OUT/controle-b.json"
cmp "$OUT/controle-b.json" "$PASS/controle.json"
echo 'Deux ELF dépouillés et deux images vérifiés'
cmp "$OUT/controle-b.json" "$PASS/controle.json"
```

## Tests ciblés et régressions archivées · Targeted tests and archived regressions

```sh
test "$(df -k "$P"|awk 'END{print $4}')" -gt 44040192
h="$OUT/controles"
mkdir -m 700 "$h"
export TMPDIR="$h"
for arch in aarch64 x86_64;do
 for suite in suivi_inventaire heritage remise mmio parcours_natif;do
  set --
  if test "$suite" = suivi_inventaire;then set -- --cfg 'feature="live-admission-a8"';fi
  rustup run stable rustc --edition 2024 --target "$arch-apple-darwin" --test "$@" "$A/${suite}_tests.rs" -o "$h/$suite-$arch" 2>"$h/$suite-$arch.err"
  NOVA_ANNEXE_PEG="$h/peg-$arch.bin" "$h/$suite-$arch" --test-threads=1 >"$h/$suite-$arch.log"
  grep 'test result' "$h/$suite-$arch.log"
 done
 python3 -B novaOS/boot/collecte-pci/verifier_lecture_cpu.py "$h/peg-$arch.bin"
 cmp "$h/peg-$arch.bin" "$D/peg-simulation.bin"
done
set -- "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
test "$#" -eq 1
police=$1
test -r "$police"

"$LAB" -B "$T/verifier_bar.py" "$NEW" "$police" --exiger-reseau >"$h/relecture.log"
"$LAB" -B "$A/verifier_hhdm.py" "$NEW" "$police" >"$h/hhdm.log"
cmp "$NEW/horloge.txt" "$D/horloge-finale.txt"
(cd "$NEW" && shasum -a 256 -c SHA256SUMS) >"$h/manifest.log"
tail -1 "$h/relecture.log"
```

Après vérification, conserver le seul exemplaire destiné à la qualification et ses preuves. Nettoyer uniquement les sorties créées pour ce rejeu, après contrôle des dépendances. Ne pas retirer le candidat de l'archive.

After verification keep the single qualification copy and its evidence. Check dependencies and clean only the outputs of this replay. Preserve the archived candidate.
