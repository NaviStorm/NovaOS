# Reproduction · Replay

Utiliser la racine de la branche livrée pour la relecture. Pour reconstruire, les sources du commit `7b4e938c5bd325c8d770945629871ad1dca3f80a` sont identiques dans la livraison documentaire. Exécuter les deux blocs dans le même shell. La relecture utilise ImageMagick 7 et la référence historique font8x8. Les témoins de rendu actuels utilisent les matrices Spleen suivies par Git. Le vérificateur de la contre-épreuve reconstruit l’intégralité de l’écran R02, vérifie le compte, les entrées de traduction, les bases de confiance et les captures positives.

Replay from the delivered branch root. The documentation commit retains the image sources from the revision above. Run both blocks in the same shell. Offline replay uses ImageMagick 7 and the historical font8x8 reference. Current screens use the tracked Spleen bitmaps. The paired replay rebuilds the entire R02 screen and checks counts, translation entries, trust databases and positive captures.

Pour reconstruire sous Darwin, reprendre les [prérequis du banc](../v025-attribution-native/reproduire.md), QEMU 11.1.4, les originaux privés inactifs et le témoin Occupied vérifié. Définir `ARCHIVE_LIMINE` (10.8.5, SHA contrôlé par le script), `LAB` (Python du banc avec virt-firmware) et `ARM_FAT_PYTHON` (interpréteur existant avec pyfatfs). La sonde d’acteurs réemploie le commit `48f4367cefcf1d483a1f46a85c1c5d679702f85c` avec les pilotes du candidat. Le lot actif est réservé au laboratoire isolé. Les scripts exigent l’arborescence de travail autorisée et des destinations neuves.

For Darwin rebuilds use the linked prerequisites, QEMU 11.1.4, private inactive originals and verified Occupied control. Set `ARCHIVE_LIMINE` to the checked 10.8.5 tarball, `LAB` to the lab Python with virt-firmware and `ARM_FAT_PYTHON` to the existing interpreter with pyfatfs. The actor probe combines the historical revision above with the candidate drivers. Run the active suite only in the isolated lab. The scripts require the authorized directory layout and fresh destinations.

## Relecture hors VM / Offline replay

```sh
set -eu
D=novaOS/docs/validation/v025-r02-mmio
A=novaOS/boot/preparation-a8
T=novaOS/tests/vtd_natif
set -- "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
test "$#" -eq 1
police=$1
(cd "$D" && shasum -a 256 -c SHA256SUMS)
"$LAB" -B "$A/verifier_lot_ethernet.py" "$D" "$police"
"$LAB" -B "$T/verifier_attribution.py" "$D"
"$LAB" -B "$A/verifier_hhdm.py" "$D" "$police"
"$LAB" -B -m unittest discover -s "$T" -p 'test_*.py'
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
Q="$P/novalogs-usb-physique/r02-mmio"
B="$P/vtd-remise-materielle"
test ! -e "$Q" && test ! -e "$B" || exit 1
mkdir "$B"
sh "$A/qualifier-pci-gcd.sh" "$Q" "$ARCHIVE_LIMINE" "$LAB"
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
"$LAB" -B "$T/verifier_attribution.py" "$B/preuves"
"$LAB" -B "$A/verifier_hhdm.py" "$B/preuves" "$police" --conserver "$C"
df -k "$P"
```

## Écarts d’exécution · Execution notes

Trois préparations de contre-épreuve ont précédé la mesure publiée. La première a reproduit Missing puis arrêté le contrôle positif sur le veto PI de Q35. La deuxième a isolé le cas d’un handle image seul. La troisième a confirmé le producteur DXE. La dernière ajoute les sept mots de mesure sur la même page témoin. Les synthèses et contrôles de retrait préliminaires sont privés. Seules les options explicites de contre-épreuve créent le placement artificiel. La construction ordinaire applique systématiquement le correctif.

Three preliminary comparisons preceded the published measurement. The first reproduced Missing and stopped the positive run at the Q35 PI veto. The second isolated the image-only handle. The third verified the DXE producer. The final comparison records seven words on the same witness page. Preliminary summaries and withdrawal checks are private. Only explicit control options inject placement. The ordinary build always applies the fix.

La création du CD ArmVirt a d’abord manqué de pyfatfs avant tout démarrage. Reprise à la création FAT avec le Python existant de 5E. La campagne Q35 passive a fini avant ArmVirt. Un avertissement Python mêlé au chemin de sortie a interrompu la relecture QR. Les captures conservées ont suffi pour la reprendre. Le script sépare maintenant stderr. Les essais console ont été exécutés séparément sur les deux cibles puis ajoutés à la boucle. La première invocation de rustdoc employait une chaîne sans cible Intel. La reprise avec le rustdoc stable correspondant a réussi. Les oracles de saisie 6D/6E ont aussi été confrontés à des tampons produits par InputEcho à 1024, 1920 et 3840 pixels de large.

ArmVirt CD preparation initially lacked pyfatfs before boot. FAT creation resumed using the existing 5E Python. Passive Q35 finished before ArmVirt. A Python warning mixed with the output path interrupted QR replay. Retained captures allowed resumption. The script now separates stderr. Console tests ran separately on both targets and are now in the loop. The first rustdoc invocation lacked the Intel target. Matching stable rustdoc passed. The 6D/6E input oracles also checked InputEcho host buffers at widths of 1024, 1920 and 3840 pixels.

Les compteurs publiés distinguent les lectures antérieures à nova_start. Le contrôle de pages Q35 suit les entrées, PAT et le retrait pour le chemin xHCI déjà observable. Les profils Intel à deux et quatre unités sont synthétiques. Les trois journaux QR sont vérifiés séparément, leur contenu dépend de la carte du démarrage. Comparer les invariants et le SHA du support, les placements, durées et défis pouvant varier.

Counters separate reads preceding nova_start. Q35 page checks follow entries, PAT and withdrawal on the observable xHCI path. Two- and four-unit Intel profiles are synthetic. Each QR stream is checked independently and depends on its boot map. Compare invariants and the whole-medium digest. Placements, durations and challenges may vary.


## Conservation · Retention

Après contrôle des empreintes, relecture des preuves des deux lots et vérification des dépendances, retrait des trois sorties de ce mandat. Les 56 fichiers raw, 27 images et un ISO temporaires étaient propres au banc. Aucun conteneur QCOW2 ni lecteur local ouvert détecté. La réserve a été respectée. Le verrou est libre. L’avertissement de lsof concernait un montage Time Machine SMB extérieur au volume de travail. OS-build est passé de zéro à 5,78 Gio alloués avant retrait, puis zéro. Espace libre au début et après retrait, 419,62 et 419,88 Gio. La variation globale dépend aussi des autres usages du volume. L’archive privée occupe 16 376 Kio avec le candidat, sa provenance et les empreintes.

Après vérification GitHub, 70 branches locales, 50 distantes et 43 worktrees enregistrés. Un chantier actif ici dans le dépôt principal. L’excédent inclut les branches historiques et les travaux suspendus réservés, hors périmètre de retrait. Réexaminer ces dépendances lors de la prochaine revue de conservation autorisée.

After hash checks, replay of both evidence sets and dependency checks, the three run directories were removed. The bench owned the 56 raw files, 27 temporary images and one ISO. No QCOW2 container or open local reader was detected. The reserve held and the lock was released. The lsof warning concerned an unrelated SMB Time Machine mount. OS-build went from empty to 5.78 GiB allocated before removal and back to empty. Available space went from 419.62 to 419.88 GiB including unrelated activity. The private archive uses 16,376 KiB including the candidate, provenance and hashes.

GitHub verification counted 70 local branches, 50 remote branches and 43 registered worktrees. This task used one active branch in the primary checkout. Historical and suspended work accounts for the excess outside this cleanup scope. Revisit dependencies at the next authorized retention review.
