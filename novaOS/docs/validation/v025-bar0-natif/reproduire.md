# Relecture et reproduction · Verification and reproduction

Depuis la racine du dépôt au commit publié. La relecture publique ne démarre aucune VM. Les deux Python du laboratoire, LLVM, Rust stable avec les cibles Darwin et NovaOS, Rosetta, Xcode, QEMU, ImageMagick, les archives historiques et les magasins inactifs sont ceux de la [recette R05](../v025-r05-msi/reproduire.md). Les variables LAB, ARM_FAT_PYTHON et ARCHIVE_LIMINE désignent les deux interpréteurs et l’archive Limine 10.8.5 locale. Aucune clé de signature nécessaire.

Run from the repository root at the published revision. Public replay starts no VM. Use the two lab Python interpreters, LLVM, stable Rust with Darwin and NovaOS targets, Rosetta, Xcode, QEMU, ImageMagick, historical archives and inactive stores from the [R05 recipe](../v025-r05-msi/reproduire.md). Set LAB, ARM_FAT_PYTHON and ARCHIVE_LIMINE to the interpreters and local Limine 10.8.5 archive. No signing key required.

Les identifiants de [construction](construction.json) séparent le code embarqué et les vérificateurs. Pour refaire la campagne depuis ce commit documentaire, conserver exactement les mêmes sources hors documentation. Le répertoire de banc vtd-remise-materielle doit être libre. Si un chemin existe, arrêter sans le réutiliser. Prévoir au moins 42 Gio libres au départ et surveiller la réserve de 30 Gio. La durée comprend deux intervalles de silence de plus de deux minutes. Les données privées et les magasins ne sont pas distribués. Pour vérifier également l’image privée, ajouter `--image /chemin/vers/novaos-passif.img` à verifier_bar.py.

[Build identities](construction.json) distinguish shipped code from verifiers. To rerun from this documentation commit keep non-documentation sources unchanged. The fixed vtd-remise-materielle lab path must be free. Stop if an output exists. Start with at least 42 GiB free and monitor the 30 GiB reserve. Allow for two quiet intervals exceeding two minutes. Private inputs and firmware stores are not distributed. Add `--image /path/to/novaos-passif.img` to verifier_bar.py to check the private image too.

## Preuves publiques · Public evidence

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
L=novaOS/docs/validation/v025-bar0-natif
set -- "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
test "$#" -eq 1
police=$1
test -r "$police"
(cd "$L" && shasum -a 256 -c SHA256SUMS)
python3 -B "$L/controle.py"
"$LAB" -B "$L/contre_epreuve.py"
"$LAB" -B novaOS/tests/vtd_natif/verifier_bar.py "$L" "$police" --exiger-reseau
"$LAB" -B novaOS/boot/preparation-a8/verifier_hhdm.py "$L" "$police"
python3 -B novaOS/tests/ethernet_pci/test_premier_echange.py

```

## Banc autorisé uniquement · Authorised lab only

Utiliser des sorties neuves. Les scripts VM prennent le verrou commun et gèrent chacun leur campagne de variables inactives. Interrompre sur écart de confiance. Contrôler chaque retrait, les originaux et la réserve de 30 Gio. Archiver et relire les preuves avant de nettoyer les seuls intermédiaires de cette exécution. L’ordre ci-dessous est séquentiel pour faciliter la reproduction.

Use fresh output directories. VM scripts take the shared lock and each manage their inactive variable-store campaign. Stop on trust drift. Check each removal, originals and the 30 GiB reserve. Archive and verify evidence before removing only this run’s intermediates. Commands are sequential for reproducibility.

```sh
set -eu
umask 077
: "${LAB:?}" "${ARM_FAT_PYTHON:?}" "${ARCHIVE_LIMINE:?}"
export LAB ARM_FAT_PYTHON ARCHIVE_LIMINE PYTHONDONTWRITEBYTECODE=1
export RUSTC="$(rustup which --toolchain stable rustc)"
export RUSTDOC="$(rustup which --toolchain stable rustdoc)"
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
P="$(cd ../OS-build && pwd -P)"
R="$P/bar0-natif"
Q="$P/novalogs-usb-physique/bar0-natif"
B="$P/vtd-remise-materielle"
C="$P/novalogs-usb-physique/hhdm-bar0"
D=novaOS/docs/validation/v025-r05-msi
E=novaOS/tests/ethernet_pci
T=novaOS/tests/vtd_natif
A=novaOS/boot/preparation-a8
for d in "$R" "$Q" "$B" "$C"; do test ! -e "$d"; done
test "$(df -k "$P" | awk 'END{print $4}')" -gt 44040192
L=novaOS/docs/validation/v025-bar0-natif
mkdir -p -m 700 "$R" "$B" "$P/novalogs-usb-physique"
for arch in aarch64 x86_64; do
 CARGO_TARGET_DIR="$R/cargo" rustup run stable cargo test --locked --offline --manifest-path novaOS/boot/diagnostic-5u/Cargo.toml --target "$arch-apple-darwin" >"$R/vtd-$arch.log" 2>&1
done
python3 -B "$E/hotes.py" "$B/pilotes" >"$R/pilotes.log" 2>&1
python3 -B "$E/test_premier_echange.py"
python3 -B "$E/vtd_collectes/qualifier.py" "$B/collectes"
python3 -B novaOS/tests/ethernet_v1/qualifier_auto_hote.py "$B/services"
python3 -B novaOS/tests/ethernet_v1/qualifier_tcp_hote.py "$B/tcp"
"$LAB" -B -m unittest discover -s "$T" -p 'test_*.py' >"$B/oracles.log" 2>&1
for arch in aarch64 x86_64; do
  "$RUSTC" --edition 2024 --target "$arch-apple-darwin" -O "$T/modele_flux.rs" -o "$R/flux-$arch"
  "$LAB" -B "$T/modele_flux.py" "$R/flux-$arch" >"$R/flux-$arch.jsonl"
done
cmp "$R/flux-aarch64.jsonl" "$R/flux-x86_64.jsonl"
for nom in ecam dpc bar sriov vsec inactif vc; do
 python3 -B "$A/comparer_$nom.py" "$R" >"$R/$nom.log" 2>"$R/$nom.err"
done
python3 -B "$A/projeter_pci.py" ../OS-archives >"$R/projections.log"
sh "$T/chargeur.sh" "$ARCHIVE_LIMINE" "$B/limine"
(
cd novaOS
CARGO_TARGET_DIR="$B/cargo" rustup run stable cargo build --offline --locked --release --target x86_64-unknown-none -p novaos --features vtd-natif-q35 >"$R/noyau.log" 2>&1
)
"$LAB" -B "$T/lot_ethernet.py" "$B" --double >"$R/ethernet.log" 2>&1
test -s "$B/retrait.json"
test ! -e "$B/inactif/admission.fd"
llvm-objcopy --strip-all "$B/cargo/x86_64-unknown-none/release/novaos" "$R/actif.elf"
(cd novaOS && CARGO_TARGET_DIR="$R/controle" rustup run stable cargo build --offline --locked --release --target x86_64-unknown-none -p novaos --features vtd-natif-q35)
llvm-objcopy --strip-all "$R/controle/x86_64-unknown-none/release/novaos" "$R/controle-actif.elf"
cmp "$R/actif.elf" "$R/controle-actif.elf"
sh "$A/qualifier-pci-gcd.sh" "$Q" "$ARCHIVE_LIMINE" "$LAB" >"$R/passif.log" 2>&1
sh "$A/chargeur.sh" "$ARCHIVE_LIMINE" "$Q/limine-reproduction" --novalogs-usb >"$R/chargeur2.log" 2>&1
python3 -B "$A/candidat.py" "$Q/reproduction" "$Q/limine-reproduction" --photo-decodeurs >"$R/candidat2.log" 2>&1
diff -qr "$Q/diagnostic/stage" "$Q/reproduction/stage"
python3 -B novaOS/boot/collecte-pci/verifier_pile.py "$Q/diagnostic/cargo/x86_64-unknown-none/release/novaos" >"$R/pile.txt"
"$LAB" -B - "$Q/reproduction/stage" "$Q/reconstruite.img" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, 'novaOS/boot/novalogs')
from q35 import construire
print(construire(Path(sys.argv[2]), Path(sys.argv[1]), 4_005_560_320))
PY
shasum -a 256 "$Q/reconstruite.img"
"$LAB" -B "$T/acteurs_pci.py" "$B/acteurs" "$Q/diagnostic" "$B/limine" >"$R/acteurs.log" 2>&1
"$LAB" -B novaOS/boot/novalogs/usb/contre_epreuve_hhdm.py "$C" "$Q/diagnostic" "$ARCHIVE_LIMINE" >"$R/hhdm.log" 2>&1
NOVA_FIXTURE_R05="$R/fixture.rs" NOVA_ANNEXE_PEG="$R/peg.bin" "$Q/hotes/parcours_natif-arm64" --nocapture --test-threads=1 >"$R/parcours.log"
cmp "$R/peg.bin" "$D/peg-simulation.bin"
python3 -B "$D/horloge.py" "$R/fixture.rs" >"$R/horloge.txt" 2>"$R/horloge.err"
cmp "$D/horloge-finale.txt" "$R/horloge.txt"
(cd novaOS && python3 -B scripts/generate_abi.py --check)
git diff --exit-code 6fee4ac8744d958c6cc84b1846a53cbb058d5f7b HEAD -- novaOS/kernel/src/live_smp.rs novaOS/kernel/src/suivi_inventaire.rs
set -- "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
test "$#" -eq 1
police=$1
test -r "$police"
cmp "$Q/reconstruite.img" "$Q"/photo-*/novaos-vtd.img
for arch in arm64 x86_64; do
  "$Q/hotes/parcours_natif-$arch" --nocapture --test-threads=1 >"$Q/hotes/releve-$arch.log"
done
"$LAB" -B "$A/archiver_attribution.py" "$Q" "$B" "$B/preuves" "$police" >"$R/archive.log" 2>&1
"$LAB" -B "$A/verifier_hhdm.py" "$B/preuves" "$police" --conserver "$C" >"$R/verif_hhdm.log" 2>&1
"$LAB" -B "$T/verifier_bar.py" "$B/preuves" "$police" --image "$Q/reconstruite.img" --rassembler "$R" "$B" --exiger-reseau >"$R/verification.log" 2>&1
for arch in arm64 x86_64; do
 /usr/bin/clang -std=c11 -Wall -Wextra -Werror -arch "$arch" "$A/test_protection_sortie.c" -o "$R/protection-$arch"
 "$R/protection-$arch" >"$R/protection-$arch.log"
 python3 -B "$L/reessai.py" "$Q/limine" "$R/reessai-$arch" "$arch" >"$R/reessai-$arch.log"
 NOVA_PREUVE_DELEGATION=1 "$Q/hotes/parcours_natif-$arch" --nocapture --test-threads=1 >"$R/titre-$arch.log"
 grep -o 'BAR-test .*' "$R/titre-$arch.log" >"$R/titre-$arch.txt"
done
cmp "$R/titre-arm64.txt" "$R/titre-x86_64.txt"
cmp "$R/titre-arm64.txt" "$L/delegation.txt"
```

Reconstruire uniquement les témoins de laboratoire dans des sorties neuves. Contrôler les magasins et leur retrait, conserver les preuves vérifiées puis nettoyer uniquement ces sorties. Les latences, retransmissions et empreintes des captures peuvent varier. Aucun essai physique.

Rebuild lab controls only in fresh outputs. Check stores and copy removal, retain verified evidence and clean only these outputs. Timings, retransmissions and capture hashes can vary. No physical test.

## Rejeu des six unités et préparation des preuves · Six-unit replay and evidence assembly

Après la campagne, dans le même environnement. Choisir un dossier de sortie neuf. Conserver les contrôles de chaque campagne et vérifier le manifeste avant nettoyage.

After the campaign in the same shell, select a fresh output directory. Retain per-campaign checks and verify the manifest before cleanup.

```sh
python3 -B "$NEW/profils.py" >"$R/unites.txt"
for arch in aarch64 x86_64;do
 set -- "$R/cargo/$arch-apple-darwin/debug/deps"/libnovaos_vtd_multi-*.rlib
 test "$#" -eq 1
 "$RUSTC" --edition=2024 --target "$arch-apple-darwin" --extern "novaos_vtd_multi=$1" "$T/profils_reels.rs" -o "$R/profil-$arch"
 "$R/profil-$arch" <"$R/unites.txt" >"$R/unites-$arch.txt"
done
cmp "$R/unites-aarch64.txt" "$R/unites-x86_64.txt"
cat "$R/unites-aarch64.txt"
cmp "$R/unites-aarch64.txt" "$L/unites.txt"
python3 -B "$L/rassembler.py" "$R" "$B" "$Q" "$R/publication"
```
