# Reproduction · Replay

Utiliser la racine de la branche livrée pour la relecture. Pour reconstruire, les sources du commit `5ad1f524c83a9cfaa519e1286aae7fc4f0242b2e` sont identiques dans la livraison documentaire. Exécuter les deux blocs dans le même shell. La relecture utilise ImageMagick 7 et la référence historique font8x8. Les témoins de rendu actuels utilisent les matrices Spleen suivies par Git. Le vérificateur de la contre-épreuve reconstruit l’intégralité de l’écran R02, vérifie le compte, les entrées de traduction, les bases de confiance et les captures positives.

Replay from the delivered branch root. The documentation commit retains the image sources from the revision above. Run both blocks in the same shell. Offline replay uses ImageMagick 7 and the historical font8x8 reference. Current screens use the tracked Spleen bitmaps. The paired replay rebuilds the entire R02 screen and checks counts, translation entries, trust databases and positive captures.

Versions du lot / Tested versions · rustc 1.99.1, Limine 10.8.5, QEMU 11.1.4.

Pour reconstruire sous Darwin, reprendre les [prérequis du banc](../v025-attribution-native/reproduire.md), QEMU 11.1.4, les originaux privés inactifs et le témoin Occupied vérifié. Définir `ARCHIVE_LIMINE` (10.8.5, SHA contrôlé par le script), `LAB` (Python du banc avec virt-firmware) et `ARM_FAT_PYTHON` (interpréteur existant avec pyfatfs). La sonde d’acteurs réemploie le commit `48f4367cefcf1d483a1f46a85c1c5d679702f85c` avec les pilotes du candidat. Le lot actif est réservé au laboratoire isolé. Les scripts exigent l’arborescence de travail autorisée et des destinations neuves.

For Darwin rebuilds use the linked prerequisites, QEMU 11.1.4, private inactive originals and verified Occupied control. Set `ARCHIVE_LIMINE` to the checked 10.8.5 tarball, `LAB` to the lab Python with virt-firmware and `ARM_FAT_PYTHON` to the existing interpreter with pyfatfs. The actor probe combines the historical revision above with the candidate drivers. Run the active suite only in the isolated lab. The scripts require the authorized directory layout and fresh destinations.

## Relecture hors VM / Offline replay

```sh
set -eu
D=novaOS/docs/validation/v025-geometrie-ecam
A=novaOS/boot/preparation-a8
T=novaOS/tests/vtd_natif
set -- "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
test "$#" -eq 1
police=$1
(cd "$D" && shasum -a 256 -c SHA256SUMS)
"$LAB" -B "$A/verifier_lot_ethernet.py" "$D" "$police"
"$LAB" -B "$T/verifier_ecam.py" --geometrie "$D"
"$LAB" -B "$A/verifier_hhdm.py" "$D" "$police"
"$LAB" -B -m unittest discover -v -s "$T" -p 'test_*.py'
make -C novaOS abi-check
```

## Reconstruction sur Darwin / Darwin rebuild

Utiliser des sorties neuves, préserver la réserve de 30 Gio et exécuter les campagnes en série. Chaque banc verrouille ses VM, vérifie les bases avant et après chaque démarrage et retire sa copie de variables. Aucune commande ci-dessous ne vise un support physique. Les durées, adresses dynamiques, défis réseau et empreintes des journaux peuvent changer. Comparer les invariants et l’image intégrale.

Use fresh destinations, maintain the 30 GiB reserve and run campaigns sequentially. Each bench locks its VMs, checks trust databases around boots and removes its variable copy. These commands target regular files. Timing, dynamic addresses, network challenges and log digests may change. Compare invariants and the full image.

```sh
umask 077
export PYTHONDONTWRITEBYTECODE=1
export ARM_FAT_PYTHON
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
export RUSTC="$(rustup which --toolchain stable rustc)"
P="$(cd ../OS-build && pwd -P)"
df -k "$P"
mkdir -p "$P/novalogs-usb-physique"
Q="$P/novalogs-usb-physique/geometrie-ecam"
B="$P/vtd-remise-materielle"
test ! -e "$Q" && test ! -e "$B" && test ! -e "$P/novalogs-usb-physique/comparaison-finale" || exit 1
mkdir -m 700 "$B"
sh "$A/qualifier-pci-gcd.sh" "$Q" "$ARCHIVE_LIMINE" "$LAB"
for arch in arm64 x86_64; do
  "$Q/hotes/parcours_natif-$arch" --nocapture >"$Q/hotes/releve-$arch.log"
done
python3 -B "$A/comparer_ecam.py" "$Q" >"$Q/comparaison-ecam.txt"
cmp "$D/comparaison-ecam.txt" "$Q/comparaison-ecam.txt"
sh "$A/chargeur.sh" "$ARCHIVE_LIMINE" "$Q/limine-reproduction" --novalogs-usb
python3 -B "$A/candidat.py" "$Q/reproduction" "$Q/limine-reproduction" --photo-decodeurs
diff -qr "$Q/diagnostic/stage" "$Q/reproduction/stage"
"$LAB" -B - "$Q/reproduction/stage" "$Q/reconstruite.img" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, 'novaOS/boot/novalogs')
from q35 import construire
print(construire(Path(sys.argv[2]), Path(sys.argv[1]), 4_005_560_320))
PY
cmp "$Q/reconstruite.img" "$Q"/photo-*/novaos-vtd.img
shasum -a 256 "$Q/reconstruite.img"

C="$P/novalogs-usb-physique/comparaison-finale"
"$LAB" -B novaOS/boot/novalogs/usb/contre_epreuve_hhdm.py "$C" "$Q/diagnostic" "$ARCHIVE_LIMINE"
sh "$T/chargeur.sh" "$ARCHIVE_LIMINE" "$B/limine"
(cd novaOS && CARGO_TARGET_DIR="$B/cargo" rustup run stable cargo build --offline --locked \
  --release --target x86_64-unknown-none -p novaos --features vtd-natif-q35)
"$LAB" -B "$T/lot_ethernet.py" "$B"
"$LAB" -B "$T/acteurs_pci.py" "$B/acteurs" "$Q/diagnostic" "$B/limine"
python3 -B novaOS/tests/ethernet_pci/hotes.py "$B/pilotes"
python3 -B novaOS/tests/ethernet_pci/vtd_collectes/qualifier.py "$B/collectes"
python3 -B novaOS/tests/ethernet_v1/qualifier_auto_hote.py "$B/services"
python3 -B novaOS/tests/ethernet_v1/qualifier_tcp_hote.py "$B/tcp"
"$LAB" -B -m unittest discover -s "$T" -p 'test_*.py' >"$B/oracles.log" 2>&1
"$LAB" -B "$A/archiver_attribution.py" "$Q" "$B" "$B/preuves" "$police"
"$LAB" -B "$T/verifier_ecam.py" --geometrie "$B/preuves"
"$LAB" -B "$A/verifier_hhdm.py" "$B/preuves" "$police" --conserver "$C"
df -k "$P"
```

## Portée de la reproduction / Replay scope

Le premier bloc vérifie les preuves publiées depuis la livraison documentaire, y compris les pertes observées entre les deux points de capture. Le second reconstruit sous Darwin. Il nécessite aussi le parent Git `35f5155e67b4aaf8cafcc6b280d8259fbd6787c6` pour compiler l’ancien lecteur avec la même fixture. Aucun changement de branche. Comparer l’image au SHA-256 de [qualification.json](qualification.json). Les horaires, défis, entrelacements, compteurs d’interruptions et journaux d’une autre exécution peuvent différer. Conserver son propre dossier de preuves. Les [essais préliminaires](preliminaires.json) servent à documenter les écarts, indépendamment de la recette finale.

The first block checks published evidence from the documentation revision, including losses between the two capture points. The second rebuilds on Darwin and also requires Git parent `35f5155e67b4aaf8cafcc6b280d8259fbd6787c6` to compile the old reader with the same fixture. No branch switch. Compare the image to the SHA-256 in [qualification.json](qualification.json). Timing, challenges, interleaving, interrupt counts and logs may vary. Keep a separate evidence directory. [Preliminary trials](preliminaires.json) document deviations independently of the final run.

Pour retirer les intermédiaires, suivre la règle du dépôt. Vérifier d’abord la relecture de l’image livrée, des preuves et des empreintes, la fin des processus, le retrait des copies et l’absence de dépendance. Seuls les répertoires neufs de l’essai sont concernés.

Before removing intermediates, follow repository policy. Verify the retained image, evidence and digests, terminated processes, variable copy removal and absence of dependencies. Only the new run directories are in scope.
