# Reproduction et contrôle indépendant / Reproduction and independent verification

Depuis la racine du dépôt, sur Darwin ARM64 avec Rosetta, rustc 1.99.1, QEMU 11.1.4 et les outils du banc historique en lecture seule. Définir `LAB` sur son interpréteur Python, et `ARCHIVE_LIMINE` sur Limine 10.8.5 SHA-256 `84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d`. Les fichiers de magasin et le verrou suivent AGENTS.md. From the repository root, use the historical bench's existing interpreter and verified Limine archive. Use fresh private output directories under OS-build and keep 30 GiB free.

## Relecture des archives / Offline evidence

```sh
D=novaOS/docs/validation/v025-ethernet-physique-integre
(cd "$D" && shasum -a 256 -c SHA256SUMS)
"$LAB" -B novaOS/tests/vtd_natif/preuves_lot_ethernet.py "$D/ethernet.zip"
python3 -B novaOS/boot/preparation-a8/verifier_lot_ethernet.py "$D" \
  "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
```

Le premier outil relit les PCAP, descripteurs du NIC, transitions des domaines et IRQ et la chaîne du magasin depuis les fichiers ZIP. Le second relit les sept écrans, les tables CPU/PAT, le retrait et les deux assemblages optiques, le témoin R02 et les quatre topologies ArmVirt. Les sept PNG et les huit cas Q35, dont le témoin historique, figurent dans le manifeste. The active oracle reads packets, NIC descriptors, DMA domain and IRQ state and the OVMF chain. The screen oracle checks all seven final captures, both optical payloads, the R02 control and four ArmVirt boots. The remaining captures, host results and ArmVirt observations ship with their hashes.

## Fabrication et essais / Build and boot

```sh
set -eu
umask 077
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
P="$(cd ../OS-build && pwd -P)"
df -k "$P"
mkdir -p "$P/novalogs-usb-physique"
Q="$P/novalogs-usb-physique/ethernet-v025-final"
sh novaOS/boot/preparation-a8/qualifier-pci-gcd.sh "$Q" "$ARCHIVE_LIMINE" "$LAB"
sh novaOS/boot/preparation-a8/chargeur.sh "$ARCHIVE_LIMINE" "$Q/limine-reproduction" --novalogs-usb
python3 -B novaOS/boot/preparation-a8/candidat.py "$Q/reproduction" "$Q/limine-reproduction" --photo-decodeurs
diff -qr "$Q/diagnostic/stage" "$Q/reproduction/stage"

B="$P/vtd-remise-materielle"
mkdir "$B"
sh novaOS/tests/vtd_natif/chargeur.sh "$ARCHIVE_LIMINE" "$B/limine"
export RUSTC="$(rustup which --toolchain stable rustc)"
(cd novaOS && CARGO_TARGET_DIR="$B/cargo" rustup run stable cargo build --offline --locked \
  --release --target x86_64-unknown-none -p novaos --features vtd-natif-q35)
"$LAB" -B novaOS/tests/vtd_natif/lot_ethernet.py "$B"
python3 -B novaOS/tests/ethernet_pci/hotes.py "$B/pilotes"
python3 -B novaOS/tests/ethernet_pci/vtd_collectes/qualifier.py "$B/collectes"
python3 -B novaOS/tests/ethernet_v1/qualifier_auto_hote.py "$B/services"
"$LAB" -B -m unittest discover -s novaOS/tests/vtd_natif -p 'test_*.py' >"$B/oracles.log" 2>&1
"$LAB" -B novaOS/tests/vtd_natif/preuves_lot_ethernet.py "$B/relecture.zip" --depuis "$B"
```

## Comparaison intégrale de l’image / Whole-image comparison

Le banc utilise l’implantation à cinq fichiers préalloués par emplacement de NOVALOGS. L'assemblage historique `support_a8.py` produit un support valide pour un autre profil. Lors de la préparation de l'archive, la comparaison a détecté cette erreur de sélection au premier octet divergent, numéro 35 652 585 (base 1). Le bon assembleur est celui importé par `qualifier_photo.py`. The two builders produce different log-volume layouts. Use the same builder as the exercised Q35 profile. A successful filesystem check alone cannot establish byte equality.

```sh
"$LAB" -B - "$Q/reproduction/stage" "$Q/candidat-verification.img" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, 'novaOS/boot/novalogs')
from q35 import construire
print(construire(Path(sys.argv[2]), Path(sys.argv[1]), 4_005_560_320))
PY
cmp "$Q/candidat-verification.img" "$Q"/photo-*/novaos-vtd.img
shasum -a 256 "$Q/candidat-verification.img"
```

Pour une lecture physique future, après validation MOE uniquement, contrôler la capacité exacte, le SHA-256 du fichier et celui du support dédié relu intégralement. Sélectionner la clé au menu de démarrage ponctuel. Retenir la photographie du panneau STANDARD ou les pages QR dans le mode correspondant. Toute écriture de journal ou activation Ethernet physique sort de ce profil. After approval, read back and hash the full dedicated medium, select it once in the boot menu and capture the requested screen or QR pages. Physical logging and network activation remain closed.
