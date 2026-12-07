# Reproduction · Replay

[Rapport](README.md) · [English report](README.en.md)

Exécuter depuis la racine du dépôt sur la révision livrée, dans le même shell. La relecture publique utilise Python 3.12 du banc, ImageMagick et la référence de police historique. Conserver le dossier voisin de géométrie ECAM dont le SHA est contrôlé. Les captures historiques, les traces passives et la campagne Ethernet active ont des périmètres différents. Pour vérifier aussi l’image privée, ajouter `--image ../OS-archives/v025-bar-vtd-natif/novaos-passif.img` à la commande de relecture BAR.

Run from the delivered tree root in one shell. Public replay uses the lab Python 3.12, ImageMagick and the historical font reference. Keep the adjacent ECAM geometry folder. Its archive digest is checked. The historical captures, passive traces and active Ethernet archive cover different runs. To check the private image too, append `--image ../OS-archives/v025-bar-vtd-natif/novaos-passif.img` to the BAR replay command.

## Preuves sans VM · Evidence without a VM

```sh
set -eu
D=novaOS/docs/validation/v025-bar-vtd-natif
A=novaOS/boot/preparation-a8
T=novaOS/tests/vtd_natif
set -- "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
test "$#" -eq 1
police=$1
(cd "$D" && shasum -a 256 -c SHA256SUMS)
"$LAB" -B "$T/verifier_bar.py" "$D" "$police" --exiger-reseau
"$LAB" -B "$T/verifier_ecam.py" --geometrie "$D/../v025-geometrie-ecam"
"$LAB" -B -m unittest discover -s "$T" -p 'test_*.py'
make -C novaOS abi-check
```

Le contrôle obligatoire vérifie le lot actuel et relit séparément les 930 trames historiques. Une archive passive seule doit échouer. Les [mesures](ethernet.fr.md) distinguent les compteurs d’émission, de livraison et de réception.

Mandatory replay checks the current run and separately reads the 930 historical frames. Passive evidence alone must fail. The [measurements](ethernet.en.md) distinguish transmission, delivery and reception counts.

## Reconstruction du dossier passif · Passive Darwin rebuild

Rust stable 1.99.1. La reconstruction complète des projections requiert les originaux privés des inventaires Windows et des fragments QR sous `../OS-archives`. Sans eux, les fixtures publiques restent exécutables. Le différentiel nécessite l’objet Git parent. Aucun changement de branche.

Rust stable 1.99.1. Rebuilding the projections needs the original private Windows inventories and QR fragments under `../OS-archives`. Public fixtures can run without them. The differential requires the Git parent object. No branch switch.


Pour reconstruire sous Darwin, reprendre les [prérequis du banc](../v025-attribution-native/reproduire.md), QEMU 11.1.4, les originaux privés inactifs et le témoin Occupied vérifié. Définir `ARCHIVE_LIMINE` (10.8.5, SHA contrôlé par le script), `LAB` (Python du banc avec virt-firmware) et `ARM_FAT_PYTHON` (interpréteur existant avec pyfatfs). La sonde d’acteurs réemploie le commit `48f4367cefcf1d483a1f46a85c1c5d679702f85c` avec les pilotes du candidat. Le lot actif est réservé au laboratoire isolé. Les scripts exigent l’arborescence de travail autorisée et des destinations neuves.

For Darwin rebuilds use the linked prerequisites, QEMU 11.1.4, private inactive originals and verified Occupied control. Set `ARCHIVE_LIMINE` to the checked 10.8.5 tarball, `LAB` to the lab Python with virt-firmware and `ARM_FAT_PYTHON` to the existing interpreter with pyfatfs. The actor probe combines the historical revision above with the candidate drivers. Run the active suite only in the isolated lab. The scripts require the authorized directory layout and fresh destinations.

Utiliser des sorties neuves, préserver la réserve de 30 Gio et exécuter les campagnes en série. Chaque banc verrouille ses VM, vérifie les bases avant et après chaque démarrage et retire sa copie de variables. Aucune commande ci-dessous ne vise un support physique. Les durées, adresses dynamiques, défis réseau et empreintes des journaux peuvent changer. Comparer les invariants et l’image intégrale.

Use fresh destinations, maintain the 30 GiB reserve and run campaigns sequentially. Each bench locks its VMs, checks trust databases around boots and removes its variable copy. These commands target regular files. Timing, dynamic addresses, network challenges and log digests may change. Compare invariants and the full image.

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
Q="$P/novalogs-usb-physique/bar-vtd-natif"
B="$P/vtd-remise-materielle"
test ! -e "$Q" && test ! -e "$B" && test ! -e "$P/novalogs-usb-physique/comparaison-finale" || exit 1
R="$P/bar-vtd-natif"
mkdir -m 700 "$R" "$B"
sh "$A/qualifier-pci-gcd.sh" "$Q" "$ARCHIVE_LIMINE" "$LAB"
for arch in arm64 x86_64; do
  "$Q/hotes/parcours_natif-$arch" --nocapture --test-threads=1 >"$Q/hotes/releve-$arch.log"
done
python3 -B "$A/comparer_bar.py" "$R" >"$R/bar.log"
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
"$LAB" -B "$A/archiver_attribution.py" "$Q" "$B" "$B/preuves" "$police" --passif-seul
"$LAB" -B "$A/verifier_hhdm.py" "$B/preuves" "$police" --conserver "$C"
"$LAB" -B "$T/verifier_bar.py" "$B/preuves" "$police" --image "$Q/reconstruite.img" --rassembler "$R" "$B"
```

Cette reconstruction seule produit le dossier passif. Les chemins de reconstruction doivent être neufs. Les collecteurs exigent leurs prérequis historiques. Comparer les empreintes de l’image, les caractères, les codes et les invariants. Des horaires, journaux ou adresses peuvent changer. Contrôler les originaux et le retrait des copies, la libération du verrou et la réserve disque. Après relecture et vérification des dépendances, supprimer uniquement les intermédiaires propres à cet essai.

This rebuild alone produces the passive evidence. Use fresh destinations and the historical prerequisites. Compare the image digests, glyphs, codes and invariants. Times, logs and addresses may differ. Verify originals, copy removal, lock release and disk reserve. After replay and dependency checks remove only intermediates belonging to this run.

## Nouvelle exécution active seule · Fresh active run only

Pour la même révision invitée, réutiliser les pièces passives publiées et travailler dans une destination neuve. Cette recette est indépendante de la reconstruction passive ci-dessus. Commencer par la section « Preuves sans VM ». Définir les trois variables privées indiquées plus haut. Les originaux OVMF, l’environnement Python et les outils doivent être disponibles localement. Vérifier l’autorisation de la campagne et l’absence d’autre VM selon les règles du banc. Arrêter sur tout refus du confinement, du verrou ou des contrôles UEFI. Ne jamais les désactiver pour poursuivre.

For the same guest revision, reuse the published passive evidence and a fresh destination. This recipe is independent of the passive rebuild above. Start with “Evidence without a VM”. Set the three private variables specified above. Original OVMF stores, Python environment and tools must already be local. Check authorization and the bench rules on other VMs. Stop on any confinement, lock or UEFI check failure. Keep all controls enabled.

```sh
set -eu
umask 077
: "${LAB:?}" "${ARCHIVE_LIMINE:?}" "${ARM_FAT_PYTHON:?}"
export ARM_FAT_PYTHON PYTHONDONTWRITEBYTECODE=1
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
export RUSTC="$(rustup which --toolchain stable rustc)"
P="$(cd ../OS-build && pwd -P)"
test "$(df -k "$P" | tail -1 | awk '{print $4}')" -gt 38000000
B="$P/vtd-remise-materielle"
mkdir -m 700 "$B"
sh "$T/chargeur.sh" "$ARCHIVE_LIMINE" "$B/limine"
(cd novaOS && CARGO_TARGET_DIR="$B/cargo" rustup run stable cargo build --offline --locked \
  --release --target x86_64-unknown-none -p novaos --features vtd-natif-q35)
python3 -B novaOS/tests/ethernet_v1/qualifier_auto_hote.py "$B/services"
python3 -B novaOS/tests/ethernet_pci/hotes.py "$B/pilotes"
python3 -B novaOS/tests/ethernet_pci/vtd_collectes/qualifier.py "$B/collectes"
python3 -B novaOS/tests/ethernet_v1/qualifier_tcp_hote.py "$B/tcp"
"$LAB" -B -m unittest discover -s "$T" -p 'test_*.py' >"$B/oracles.log" 2>&1
for arch in aarch64 x86_64; do
  "$RUSTC" --edition 2024 --target "$arch-apple-darwin" -O "$T/modele_flux.rs" -o "$B/flux-$arch"
  "$LAB" -B "$T/modele_flux.py" "$B/flux-$arch" >"$B/flux-$arch.jsonl"
done
cmp "$B/flux-aarch64.jsonl" "$B/flux-x86_64.jsonl"
"$LAB" -B "$T/lot_ethernet.py" "$B" --double
test -s "$B/retrait.json" && test ! -e "$B/inactif/admission.fd" || exit 1
E="$B/relecture"
mkdir "$E"
cp "$D"/*.json "$D"/*.png "$D/population.md" "$D/traces.zip" "$E/"
"$LAB" -B "$T/preuves_lot_ethernet.py" "$E/ethernet.zip" --depuis "$B"
"$LAB" -B "$T/verifier_bar.py" "$E" "$police" --exiger-reseau
(cd "$E" && shasum -a 256 ethernet.zip)
df -k "$P"
```

Les deux charges utilisent le même argument noyau `suite`. Le pair choisit la charge prolongée et sa graine. Les pertes concernent uniquement le trajet vers le pair. Comparer les résultats recalculés et les invariants, car les octets, le découpage TCP, les indices et les délais peuvent varier. Le vérificateur de ce banc exige une retransmission à l’identique des trames TCP perdues. Cette règle de mesure est propre au profil. Comparer l’ELF à l’empreinte publiée avant d’attribuer les résultats au même binaire. Le manifeste passif réutilisé décrit la livraison publiée. Ne pas lui attribuer de nouveaux démarrages passifs.

Both loads use the same `suite` kernel argument. The peer selects the extended load and seed. Drops affect only traffic toward the peer. Compare recomputed results and invariants, as bytes, segmentation, indices and timings can vary. This bench checks for byte-identical retries of dropped TCP frames as a profile-specific measurement. Compare the ELF digest before attributing results to the same binary. The reused passive manifest describes the published delivery. No fresh passive boot follows from this replay.

Pour reconstruire les deux dossiers en une passe, exécuter `lot_ethernet.py "$B" --double` dans la recette de reconstruction avant `archiver_attribution.py`, omettre `--passif-seul` et ajouter `--exiger-reseau` à la vérification finale. Ne pas exécuter les deux recettes dans le même répertoire. Vérifier les empreintes des originaux, le retrait de la copie et la libération du verrou même en cas d’échec. Contrôler, archiver et relire les preuves avant de nettoyer les seuls intermédiaires du lot et de mesurer à nouveau l’espace.

For a combined rebuild, run `lot_ethernet.py "$B" --double` within the rebuild before `archiver_attribution.py`, omit `--passif-seul` and add `--exiger-reseau` to final verification. Use separate directories for separate recipes. Verify original digests, copy removal and lock release even on failure. Check, archive and replay evidence before removing only this run’s intermediates and measuring space again.
