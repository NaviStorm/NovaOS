# Reproduction / Reproduction

Depuis la racine du dépôt à la révision de livraison. `LAB` désigne le Python du banc existant et `ARCHIVE_LIMINE` l’archive 10.8.5 vérifiée. Utiliser les versions et prérequis du [banc précédent](../v025-ethernet-physique-integre/reproduire.md), le magasin inactif 5M et le témoin R02 privé déjà conservé. Le banc des acteurs extrait la sonde historique `48f4367cefcf1d483a1f46a85c1c5d679702f85c` dans son temporaire et y insère les acteurs actuels. Son noyau diffère de celui du support passif.

Run from the repository root at the delivery revision. Set `LAB` to the existing laboratory Python and `ARCHIVE_LIMINE` to the verified 10.8.5 archive. Use the previous bench prerequisites, inactive 5M store and retained private R02 control. The actor test extracts the historical probe revision into its scratch directory and inserts the current actors. Its kernel differs from the passive medium.

## Relecture hors VM / Offline replay

```sh
set -eu
D=novaOS/docs/validation/v025-attribution-native
A=novaOS/boot/preparation-a8
T=novaOS/tests/vtd_natif
set -- "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
test "$#" -eq 1
police=$1
(cd "$D" && shasum -a 256 -c SHA256SUMS)
"$LAB" -B "$A/verifier_lot_ethernet.py" "$D" "$police"
"$LAB" -B "$T/verifier_attribution.py" "$D"
"$LAB" -B -m unittest discover -s "$T" -p 'test_*.py'
make -C novaOS abi-check
```

## Reconstruction sur Darwin / Darwin rebuild

Utiliser des sorties neuves, préserver la réserve de 30 Gio et exécuter les campagnes en série. Chaque banc verrouille ses VM, vérifie les bases avant et après chaque démarrage et retire sa copie de variables. Aucune commande ci-dessous ne vise un support physique. Les durées, adresses dynamiques, défis réseau et empreintes des journaux peuvent changer. Comparer les invariants et l’image intégrale.

Use fresh destinations, maintain the 30 GiB reserve and run campaigns sequentially. Each bench locks its VMs, checks trust databases around boots and removes its variable copy. These commands target regular files. Timing, dynamic addresses, network challenges and log digests may change. Compare invariants and the full image.

```sh
umask 077
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
export RUSTC="$(rustup which --toolchain stable rustc)"
P="$(cd ../OS-build && pwd -P)"
df -k "$P"
mkdir -p "$P/novalogs-usb-physique"
Q="$P/novalogs-usb-physique/attribution-native"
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
df -k "$P"
```

Le test de parcours a été exécuté séparément sur les deux hôtes pendant la campagne publiée, puis ajouté à la boucle habituelle. Les noms de ces deux journaux changent à la reproduction. L’import initial du banc des acteurs entrait en conflit avec un module historique homonyme. La correction charge explicitement les dépendances avant le premier démarrage de cette sonde. Après vérification et conservation du strict nécessaire, nettoyer uniquement les sorties de cette exécution conformément à AGENTS.md.

The integrated path test ran separately on both host targets in this campaign and now runs in the standard loop. Its two log names change on replay. The initial actor harness import collided with a historical module of the same name. Explicit imports resolved this before the probe booted. After verifying and keeping essential evidence, clean only this run's outputs under AGENTS.md.

## Conservation / Retention

Le lot a réutilisé une branche et le dépôt principal. Les 70 branches locales, 50 branches GitHub et 43 worktrees recensés incluent l’historique et les reprises réservées, hors assainissement de ce mandat. Un seul chantier actif ici. Réexaminer cet écart lors de la prochaine revue de conservation autorisée. Le verrou a été libéré. Après contrôle des lecteurs locaux et des empreintes, retrait de 5,19 Gio alloués aux trois sorties de campagne et de leur journal. OS-build revient à zéro. Espace disponible mesuré de 423,43 à 423,55 Gio entre début et fin. L’archive privée du lot occupe 16 252 Kio, image incluse. Elle conserve aussi le constat initial DHCP et la chaîne de retrait associée.

This run reused one branch and the primary checkout. The 70 local branches, 50 GitHub branches and 43 registered worktrees include historical and suspended work outside this mandate. Review the excess at the next authorized retention review. The lock was released. After checking local consumers and digests, 5.19 GiB of allocated campaign intermediates and the build log were removed. OS-build returned to zero. Available space went from 423.43 to 423.55 GiB across the whole run. The private archive occupies 16,252 KiB including the candidate, the initial DHCP observation and its store withdrawal record.
