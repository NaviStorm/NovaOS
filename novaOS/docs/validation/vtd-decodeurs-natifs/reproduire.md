# Reproduction hors matériel / Reproduction without physical hardware

Toutes les commandes partent de la racine du dépôt. Les résultats publiés se relisent sans privilèges, clé de signature, OVMF ni QEMU. Le ZIP contient des journaux, transactions et tables de pages de la VM de laboratoire. L’inventaire public contient uniquement les valeurs techniques retenues des collectes privées.

Run from the repository root. Offline verification requires standard Python and a SHA-256 tool. The archive contains only guest/QEMU evidence. Original hardware captures are private, and are optional for the public evidence replay.

```sh
set -eu
P=novaOS/boot/novalogs/usb
D=novaOS/docs/validation/vtd-decodeurs-natifs
(cd "$D" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/preuves.py" "$D/q35.zip"
python3 -B -m unittest discover -s "$P" -p 'test_*.py'
make -C novaOS abi-check
test "$(rg -c '^\[call\.' novaOS/abi/syscalls.toml)" = 48
```

Le lecteur recalcule les empreintes des traces, rapproche la série et les valeurs QMP, vérifie les compteurs bloc, les huit offsets de registres et leurs largeurs, parcourt toutes les tables CPU atteignables sous CR3, confronte leurs PTE brutes à une seconde lecture et vérifie le retrait de la feuille. La preuve porte sur les instantanés au début de la fonction de lecture et au verdict. Les captures n’observent pas le contenu des tables de traduction DMA. Les contre-épreuves modifient une copie en mémoire de ces entrées.

The verifier rehashes the traces, checks serial output against QMP values, checks disk counters and MMIO transactions, walks all reachable CPU page tables and reconciles raw PTEs and effective permissions. These are measurements at reader entry and at the halt. Mutation tests operate on in-memory copies. Read-only replay procedures for 6C, signed v2 and the previous eight USB boots remain available. [Historical replay](../mmio-vtd-remise-usb/reproduire.md)

### Rejouer les inventaires / Replay existing inventories

Pour chacun des deux couples ZIP Windows et `pages.txt` du même modèle, le script recoupe l’identité PCI incluse dans les deux collectes, vérifie les manifestes, les sommes ACPI et le préfixe QR. Comparer les deux sorties JSON aux entrées correspondantes de `inventaires.json`. Neither machine, a fresh boot nor its private identifiers are required for replay. `WINDOWS_ZIP` and `QR_PAGES` identify existing local inputs.

```sh
python3 -B novaOS/tests/vtd_natif/rejouer_decodeurs.py "$WINDOWS_ZIP" "$QR_PAGES"
```

### Tests hôtes et cibles / Host and target tests

Sur le banc macOS Apple Silicon qualifié avec Rosetta, utiliser le rustc **rustup stable** et les cibles installées. Réserver un répertoire privé neuf dans `OS-build` et vérifier la marge de compilation avant de commencer. The bare-metal build below validates the portable resolver on both targets. The two Q35 kernel builds use the release builder in the following section.

```sh
set -eu
umask 077
B=../OS-build/novalogs-usb-physique
mkdir -p "$B"
test "$(df -k "$B" | tail -1 | awk '{print $4}')" -gt 33554432
Q=$(mktemp -d "$B/decodeurs-XXXXXXXX")
T="$Q/tests"
mkdir "$T"
A=novaOS/boot/preparation-a8
P=novaOS/boot/novalogs/usb
M=novaOS/boot/diagnostic-5u/Cargo.toml
export RUSTC="$(rustup which --toolchain stable rustc)"
for target in aarch64-apple-darwin x86_64-apple-darwin; do
    case "$target" in aarch64-*) mode=arm64 ;; *) mode=x86_64 ;; esac
    for suite in "$A/mmio_tests.rs" "$A/registres_tests.rs" "$P/registres_tests.rs"; do
        nom=$(basename "$(dirname "$suite")")-$(basename "$suite" .rs)
        "$RUSTC" --edition 2024 --target "$target" --test "$suite" -o "$T/$nom-$target"
        /usr/bin/arch "-$mode" "$T/$nom-$target"
    done
    rustup run stable cargo test --offline --locked --manifest-path "$M" --target "$target" --target-dir "$T/cargo"
done
for target in aarch64-unknown-none-softfloat x86_64-unknown-none; do
    rustup run stable cargo build --offline --locked --release --lib --manifest-path "$M" --target "$target" --target-dir "$T/cargo"
done
```

### Cinq démarrages du banc / Five lab boots

Poursuivre dans le même shell. Les ressources indiquées sont celles du banc historique, sur fichiers ordinaires. L’option `--temoin-q35` sélectionne un autre binaire. Les 16 octets ci-dessous sont dérivés de la FlatView archivée et le banc les vérifie de nouveau avant la première instruction. Le profil de production ne lit jamais ce fichier. Le script prend le verrou commun, contrôle les quatre bases avant et après chaque démarrage sur une seule copie inactive, la supprime puis vérifie les originaux. Les variantes mémoire/stockage du laboratoire sont jetables. N’utiliser aucun périphérique physique.

Continue in the same shell, with the original lab firmware, verified Limine 10.8.5 source archive and existing lab Python. The fixture derives the witness aperture from the archived test environment. The lab rejects mismatched placements before CPU start. The standard binary is built independently. The fourth standard boot and fifth positive witness separately enable interrupt remapping in QEMU. Keep only the verified result archive and remove the owned temporary directory when unused.

```sh
: "${LIMINE_ARCHIVE:?archive Limine 10.8.5 qualifiee}"
LAB=../OS-worktrees/diagnostic-uefi-phase5e/novaOS/build/phase5e-tools/venv/bin/python
D=novaOS/docs/validation/vtd-decodeurs-natifs
sh "$A/chargeur.sh" "$LIMINE_ARCHIVE" "$Q/limine" --novalogs-usb
python3 -B "$A/candidat.py" "$Q/diagnostic" "$Q/limine" --novalogs-usb
python3 - "$D/q35.zip" "$Q/aperture-q35.bin" <<'PY'
import json, struct, sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    begin, end = json.loads(z.read('releve.json'))['temoin_mappings']['observation']['aperture']
with open(sys.argv[2], 'xb') as f:
    f.write(struct.pack('<QQ', begin, end - begin + 1))
PY
python3 -B "$A/candidat.py" "$Q/temoin" "$Q/limine" --temoin-q35 "$Q/aperture-q35.bin"
PATH="/opt/homebrew/opt/llvm/bin:$PATH" "$LAB" -B "$P/q35_natif.py" "$Q" --decodeurs --temoin-mappings
set -- "$Q"/qualification-*
test "$#" -eq 1
python3 -B "$P/preuves.py" "$Q/resultat.zip" --depuis "$1"
python3 -B "$P/preuves.py" "$Q/resultat.zip"
```
