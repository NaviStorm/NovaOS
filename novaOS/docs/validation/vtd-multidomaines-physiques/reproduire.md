# Vérification et reproduction / Verification and reproduction

## Relecture locale / Offline verification

Depuis la racine du dépôt. Le vérificateur utilise la police publique déjà employée par le noyau. Il relit les PCAP, la progression bloc, les routes IRQ, les permissions, les huit cadres rendus à chaque retrait, le journal de l’unique copie 5M et chaque pixel. Run at the repository root with the existing kernel font. These checks do not start a VM.

```sh
set -eu
T=novaOS/tests/vtd_natif
P=novaOS/boot/preparation-a8
V=novaOS/docs/validation/vtd-multidomaines-physiques
(cd "$V" && shasum -a 256 -c SHA256SUMS)
python3 -B "$T/archives_multi.py" "$V/preuves.zip" "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
python3 -B "$T/test_multidomaines.py"
make -C novaOS abi-check
test "$(rg -c '^\[call\.' novaOS/abi/syscalls.toml)" = 48
```

Le ZIP contient douze essais du noyau de laboratoire, quatre du candidat passif, les résultats hôtes, les empreintes des programmes et le reçu de clôture OVMF. Les 46 ouvertures incluent les essais de mise au point. Le compteur « essais qualifiés » retient uniquement les seize profils finaux identifiés. The ZIP separates the twelve lab kernel boots, four passive candidate boots and earlier development openings. Uncompressed RAM and private inventories were excluded.

## Image exacte / Exact candidate

La livraison compacte est une image GPT de 68 Mio contenant les fichiers de l’ESP. Pour reconstituer le média à sa capacité exacte, le générateur reconstruit les deux FAT32 et la GPT secondaire. Il crée exclusivement un fichier ordinaire neuf. Le SHA attendu porte sur tous les octets, y compris les espaces vides. The download is a compact GPT image; use the geometry generator to create a fresh regular file. The digest covers every byte of the exact-size medium.

```sh
umask 077
C=../OS-build/novaos-passif-4005560320.img
python3 -B "$P/geometrie.py" --vtd-multidomaines --octets 4005560320 "$C"
shasum -a 256 "$C"
```

SHA-256 complet / Full SHA-256: `239b18206df16ce8d28be6ec25880f18054e60ada630a4356be977b9c23d3ff9`. Une copie durable exacte occupe le chemin projet `../OS-archives/vtd-multidomaines-physiques/novaos-passif-4005560320.img` (8,78 Mio alloués à la création). Elle identifie le candidat des deux PC. Sa suppression ultérieure nécessite le remplacement de ce candidat ou une décision de retrait et une reconstruction vérifiée depuis la livraison compacte. The sparse copy identifies both PCs’ common candidate; keep it until superseded or withdrawn and independently reconstructed from the compact release.

**Vérification USB ultérieure, sous mandat distinct.** Identifier le support externe par sa capacité exacte (4 005 560 320 octets) et son identité, et vérifier que le numéro de disque correspond à la clé dédiée. Après une éventuelle écriture autorisée, démonter ses volumes et calculer le SHA sur le périphérique complet. Remplacer N par le numéro réellement vérifié. Si l’identité, la capacité ou l’empreinte divergent, abandonner. **Future separately authorized USB verification.** Identify the dedicated external device, verify its exact capacity and disk number, then read the whole unmounted device and compare its SHA with the above. The following commands were not run on a physical device.

```sh
diskutil info /dev/diskN
diskutil unmountDisk /dev/diskN
sudo shasum -a 256 /dev/rdiskN
```

## Reconstruction et nouveaux essais Q35 / Rebuilding and fresh Q35 tests

La reproduction intégrale nécessite la chaîne Darwin du projet, le firmware de référence, l’accès en lecture au magasin 5M et des accords temporaires propres à la future campagne. Les commandes suivantes s’appliquent à un répertoire neuf et privé, avec au moins 30 Gio disponibles pendant la compilation. Un seul magasin inactif est utilisé pour les deux profils de noyau. The following recipe requires the existing Darwin toolchain, firmware and approvals bound to the exact image and store. Keep the 5M original read-only. Each runner acquires the shared QEMU lock. Use only a newly created private build directory. [Outils et politique du banc / Tools and approval records](../vtd-backend-production/reproduire.md)

```sh
B="$(cd ../OS-build && pwd)/vtd-multidomaines-physiques"
test ! -e "$B"
mkdir -m 700 "$B"
df -k "$B"
export RUSTC="$(rustup which --toolchain stable rustc)"
PY=../OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python
sh "$T/chargeur.sh" "$ARCHIVE_LIMINE" "$B/limine"
(cd novaOS && CARGO_TARGET_DIR="$B/cargo" rustup run stable cargo build \
  --locked --offline --release --target x86_64-unknown-none -p novaos --features vtd-natif-q35)
for variante in final reproduction; do
  sh "$P/chargeur.sh" "$ARCHIVE_LIMINE" "$B/limine-$variante"
  python3 -B "$P/candidat.py" "$B/$variante" "$B/limine-$variante"
  python3 -B "$P/support_a8.py" "$B/$variante/stage" "$B/$variante.img" --octets 4005560320
done
cmp "$B/final.img" "$B/reproduction.img"
```

Chaque ligne du tableau ci-dessous fournit le nom, le profil et l’argument SMP du lanceur. La matrice réseau utilise exclusivement le pair privé et des disques virtuels jetables. For each row, pass the run name, mode and topology as shown. Run the copy operation only for the first image, with the appropriate `NOVAOS_ACCORD_OVMF` record. Subsequent VM opens are individually bound to the current store hash. [Contrôles du magasin / Trust checks](../../../scripts/politique_ovmf.py)

| Nom / Name | Profil / Mode | Topologie / Topology |
|---|---|---|
| valide1 | multi-msi | 1 |
| valide2 | multi-msix | 2 |
| valide4 | x2multi-msi | 4 |
| valide6 | multi-msi | 6,sockets=2,cores=3,threads=1 |
| valide8 | x2multi-msix | 8 |
| validesmt | x2multi-msix | 4,sockets=1,cores=2,threads=2 |
| valideconcurrent | multi-contention | 8 |
| validefaute | multi-faute | 4 |
| valideperdu | multi-piloteperdu | 2 |
| refusxhci, refusnvme, refussata | xhci, nvme, sata (respectivement / respectively) | 1 |

```sh
"$PY" -B "$T/banc.py" "$B" "$nom" image --profil "$mode" --topologie "$smp"
if [ "$nom" = valide1 ]; then "$PY" -B "$T/banc.py" "$B" "$nom" copie --profil "$mode"; fi
"$PY" -B "$T/banc.py" "$B" "$nom" vm --profil "$mode" --topologie "$smp"
```

Après ces douze essais / After these twelve runs:

```sh
SHA=239b18206df16ce8d28be6ec25880f18054e60ada630a4356be977b9c23d3ff9
for cas in mono discontinu nouveau-irq0 efi-inactif; do
  "$PY" -B "$T/passif.py" "$B" "$cas" "$SHA" --essai "passif-$cas-b"
done
"$PY" -B "$T/banc.py" "$B" cloture retirer
```

L’action de clôture contrôle l’ordre des ouvertures, les valeurs autorisées, les bases et l’original, puis retire la seule copie. En cas d’échec d’une observation, conserver d’abord son contrôle et achever cette clôture sous verrou. The close operation verifies all openings and the original before removing the one disposable store. Preserve each control record on a failed run and close the campaign under the shared lock.

Les essais hôtes utilisent le résolveur 5U, le courtier, les pilotes, le rejeu des fixtures et les tests C/Rust ci-dessous. Le rejeu public suffit pour reproduire les décisions d’admission. Le rapprochement des originaux privés est facultatif. The public fixtures suffice to reproduce admission. Private inventory comparison is optional. [Tests du courtier et des pilotes / Broker and driver tests](../vtd-backend-production/reproduire.md)

```sh
for cible in aarch64 x86_64; do
  "$RUSTC" --edition=2024 --test --target "$cible-apple-darwin" \
      novaOS/boot/diagnostic-5u/lib.rs -o "$B/tests-$cible"
  "$B/tests-$cible" > "$B/tests-$cible.txt"
  "$RUSTC" --edition=2024 --test --target "$cible-apple-darwin" \
      "$P/remise_tests.rs" -o "$B/annexe-$cible"
  "$B/annexe-$cible" > "$B/annexe-$cible.log"
  "$RUSTC" --edition=2024 --test --target "$cible-apple-darwin" \
      "$P/registres_tests.rs" -o "$B/registres-$cible"
  "$B/registres-$cible" > "$B/registres-$cible.log"
  arch_clang="$cible"
  if [ "$cible" = aarch64 ]; then arch_clang=arm64; fi
  /usr/bin/clang -arch "$arch_clang" -std=c11 -Wall -Wextra -Werror "$P/test_observations_pcie.c" -o "$B/efi-$cible"
  "$B/efi-$cible"
done
```

Le générateur d’archive énumère les journaux requis sous `LOGS`, sélectionne les seuls membres publiables et relit le ZIP fermé. The archiver lists the required run logs in `LOGS`, records the toolchain and hashes, filters emulator traces and verifies the closed ZIP.

```sh
E=novaOS/tests/ethernet_pci
python3 -B "$P/hotes.py" "$B/courtier-final"
python3 -B "$E/hotes.py" "$B/pilotes-final"
python3 -B "$E/vtd_collectes/qualifier.py" "$B/rejeu-final"
(cd novaOS && CARGO_TARGET_DIR="$B/cargo-arm" rustup run stable cargo build \
  --locked --offline --release --target aarch64-unknown-none-softfloat -p novaos)
police=$(echo "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs)
{
  python3 -B "$T/archives.py" novaOS/docs/validation/vtd-backend-production/preuves.zip
  python3 -B "$E/vtd_collectes/preuves.py" novaOS/docs/validation/ethernet-vtd-physique/preuves.tar.gz "$police"
  python3 -B "$P/relire_regression.py" novaOS/docs/validation/correction-regression-dynabook/preuves.tar.gz "$police"
} > "$B/relecture.txt"
python3 -B "$T/archives_multi.py" "$B/preuves.zip" "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs --depuis "$B"
```
