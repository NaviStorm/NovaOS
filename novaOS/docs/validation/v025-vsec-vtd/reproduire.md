# Reproduction · Replay

[Rapport](README.md) · [Report](README.en.md)

Les captures et tests simulés sont des preuves de laboratoire. Le candidat privé reste passif. Le profil Ethernet actif est un binaire Q35 distinct avec liaison AF_UNIX privée sans pont, TAP ou accès IP extérieur. Arrêter sur refus de confinement.

Captures and simulations are laboratory evidence. The private candidate stays passive. Active Ethernet uses a separate Q35 binary and a private AF_UNIX link without bridge, TAP or external IP access. Stop on confinement refusal.

## Relecture sans VM · Offline verification

Depuis la racine du dépôt, utiliser Python 3.12 du banc (`LAB`), ImageMagick et la référence historique font8x8. Conserver les preuves voisines. La commande finale doit accepter le réseau du candidat, y compris les deux charges et la relecture distincte des 930 trames historiques. Définir `IMAGE=../OS-archives/v025-vsec-vtd/novaos-passif.img` avant le bloc pour vérifier aussi le fichier privé. Les collectes privées ne sont pas nécessaires à cette relecture publique.

From the repository root use the lab Python 3.12 interpreter (`LAB`), ImageMagick and the historical font8x8 reference. Keep the adjacent evidence directories. The final gate requires both current network loads and separate replay of the historical 930 frames. Optionally set `IMAGE=../OS-archives/v025-vsec-vtd/novaos-passif.img` before running the block to check the private file. Public replay needs no private inventories.

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
A=novaOS/boot/preparation-a8
T=novaOS/tests/vtd_natif
D=novaOS/docs/validation/v025-vsec-vtd
set -- "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
test "$#" -eq 1 && test -r "$1" || exit 1
police=$1
(cd "$D" && shasum -a 256 -c SHA256SUMS)
"$LAB" -B "$T/verifier_ecam.py" --geometrie "$D/../v025-geometrie-ecam"
"$LAB" -B -m unittest discover -s "$T" -p 'test_*.py'
make -C novaOS abi-check
(cd novaOS/kernel/src/hardware/framebuffer && "$LAB" -B - <<'PYFONT'
import fine
data = fine.construire()
assert data == (fine.RACINE/"spleen-9x18.bin").read_bytes()
assert len(data) == 195*36
assert len({data[i:i+36] for i in range(0,len(data),36)}) == 194
PYFONT
)
"$LAB" -B "$A/verifier_hhdm.py" "$D" "$police"
"$LAB" -B "$T/verifier_attribution.py" "$D"
set -- "$D" "$police" --exiger-reseau
if test -n "${IMAGE:-}"; then set -- "$@" --image "$IMAGE"; fi
"$LAB" -B - "$T/verifier_bar.py" "$@" <<'PYREPLAY'
import json, subprocess, sys
from pathlib import Path
out = subprocess.check_output([sys.executable, "-B", *sys.argv[1:]], text=True)
print(out, end="")
body, marker, end = out.rpartition("\nQualification Ethernet active Q35 vérifiée")
if not marker or end.strip():
    raise SystemExit("Verdict Ethernet manquant / missing Ethernet verdict")
actual = json.loads(body[body.rindex("\n{\n"):])
if actual != json.loads((Path(sys.argv[2])/"mesures-reseau.json").read_bytes()):
    raise SystemExit("Mesures divergentes / measurement mismatch")
PYREPLAY
```

## Reconstruction sous Darwin · Darwin rebuild

Reprendre dans le même shell les [prérequis](../v025-attribution-native/reproduire.md) du banc local. Rust stable 1.99.1 avec les cibles Darwin, noyau et UEFI, Rosetta, outils Apple et LLVM, QEMU 11.1.4, magasins inactifs de référence et témoin Occupied. Définir `ARCHIVE_LIMINE` vers 10.8.5, `LAB` avec virt-firmware et `ARM_FAT_PYTHON` avec pyfatfs. Les objets Git historiques sont nécessaires aux différentiels et à la sonde des acteurs. Seule la régénération des projections par `projeter_pci.py` requiert les collectes privées. Sans elles, les tests compilés utilisent les fixtures publiques. Signaler le contrôle de provenance manquant et ne pas valider une reconstruction intégrale.

Continue in the same shell with the [local prerequisites](../v025-attribution-native/reproduire.md). Use stable Rust 1.99.1 including Darwin, kernel and UEFI targets, Rosetta, Apple and LLVM tools, QEMU 11.1.4, inactive reference stores and the Occupied control. Set `ARCHIVE_LIMINE` to 10.8.5, `LAB` with virt-firmware and `ARM_FAT_PYTHON` with pyfatfs. Differential readers and the actor probe need historical Git objects. Only projection regeneration by `projeter_pci.py` requires private collections. Compiled tests use the public fixtures. Without the private check, report incomplete provenance and rebuild.

Répertoires neufs, 30 Gio libres au minimum. Respecter les contrôles macOS. Chaque banc utilise le verrou partagé et sa seule copie inactive. Ne jamais démarrer deux campagnes ensemble. Le profil actif est exclusivement virtuel sur lien AF_UNIX privé. Arrêter sur refus, garder le motif, contrôler magasins et verrou, retirer les copies. Les temps, identifiants réseau, adresses et captures peuvent varier.

Use fresh directories and retain at least 30 GiB free. Respect macOS controls. Each bench uses the shared lock and a single inactive copy. Run campaigns sequentially. The active profile is virtual only over private AF_UNIX. Stop on denial, preserve the reason, check stores and lock and remove copies. Timings, network identifiers, addresses and captures may vary.

```sh
umask 077
export PYTHONDONTWRITEBYTECODE=1
export ARM_FAT_PYTHON
: "${ARM_FAT_PYTHON:?}" "${LAB:?}" "${ARCHIVE_LIMINE:?}"
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
export RUSTC="$(rustup which --toolchain stable rustc)"
P="$(cd ../OS-build && pwd -P)"
df -k "$P"
# Marge de reconstruction au-dessus de 30 Gio / rebuild headroom above 30 GiB
test "$(df -k "$P" | tail -1 | awk '{print $4}')" -gt 44040192
mkdir -p "$P/novalogs-usb-physique"
Q="$P/novalogs-usb-physique/vsec-vtd"
B="$P/vtd-remise-materielle"
test ! -e "$Q" && test ! -e "$B" && test ! -e "$P/novalogs-usb-physique/comparaison-finale" || exit 1
R="$P/vsec-vtd"
mkdir -m 700 "$R" "$B"
sh "$A/qualifier-pci-gcd.sh" "$Q" "$ARCHIVE_LIMINE" "$LAB"
for arch in arm64 x86_64; do
  "$Q/hotes/parcours_natif-$arch" --nocapture --test-threads=1 >"$Q/hotes/releve-$arch.log"
done
python3 -B "$A/comparer_bar.py" "$R" >"$R/bar.log"
python3 -B "$A/comparer_sriov.py" "$R" >"$R/sriov.log"
python3 -B "$A/comparer_vsec.py" "$R" >"$R/vsec.log"
python3 -B "$A/projeter_pci.py" ../OS-archives >"$R/projections.log"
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
"$LAB" -B "$T/acteurs_pci.py" "$B/acteurs" "$Q/diagnostic" "$B/limine"
python3 -B novaOS/tests/ethernet_pci/hotes.py "$B/pilotes"
python3 -B novaOS/tests/ethernet_pci/vtd_collectes/qualifier.py "$B/collectes"
python3 -B novaOS/tests/ethernet_v1/qualifier_auto_hote.py "$B/services"
python3 -B novaOS/tests/ethernet_v1/qualifier_tcp_hote.py "$B/tcp"
"$LAB" -B -m unittest discover -s "$T" -p 'test_*.py' >"$B/oracles.log" 2>&1
for arch in aarch64 x86_64; do
  "$RUSTC" --edition 2024 --target "$arch-apple-darwin" -O "$T/modele_flux.rs" -o "$R/flux-$arch"
  "$LAB" -B "$T/modele_flux.py" "$R/flux-$arch" >"$R/flux-$arch.jsonl"
done
cmp "$R/flux-aarch64.jsonl" "$R/flux-x86_64.jsonl"
"$LAB" -B "$T/lot_ethernet.py" "$B" --double
test -s "$B/retrait.json" && test ! -e "$B/inactif/admission.fd" || exit 1
"$LAB" -B "$A/archiver_attribution.py" "$Q" "$B" "$B/preuves" "$police"
"$LAB" -B "$A/verifier_hhdm.py" "$B/preuves" "$police" --conserver "$C"
"$LAB" -B "$T/verifier_bar.py" "$B/preuves" "$police" --image "$Q/reconstruite.img" --rassembler "$R" "$B" --exiger-reseau
```

À la clôture, vérifier les originaux et les retraits y compris après erreur. Relire les archives, leurs SHA-256 et l'image privée avant de retirer les seuls intermédiaires sans dépendance. Les preuves publiques de la présente livraison sont déjà figées. Ne pas les écraser lors d'un rejeu.

At close, verify originals and removals even on error. Read back archives, digests and the private image before removing only unneeded intermediates. Keep the published evidence intact during replay.
