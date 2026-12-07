# Relecture et reproduction / Verification and reproduction

Depuis la racine du dépôt, ces commandes relisent les preuves publiées sans ouvrir de VM. Elles vérifient le manifeste, les contrôles UEFI, la provenance de l’ELF, les droits DMA observés, le devenir des cadres et les PCAP contre le journal indépendant du pair. Run from the repository root. Offline verification reads only the checked-in evidence, including peer packets and observed hardware state.

```sh
set -eu
V=novaOS/docs/validation/vtd-backend-production
T=novaOS/tests/vtd_natif
(cd "$V" && shasum -a 256 -c SHA256SUMS)
python3 -B "$T/archives.py" "$V/preuves.zip"
python3 -B "$T/test_preuves.py"
make -C novaOS abi-check
test "$(rg -c '^\[call\.' novaOS/abi/syscalls.toml)" = 48
```

Le ZIP regroupe treize dossiers `q35/<profil>/` avec le journal QMP/noyau, une trace d’émulateur et le PCAP. La trace conserve les événements de la carte et du remappeur ainsi que les diagnostics de traduction. La ligne de terminaison du processus hôte est omise. `construction.json` identifie l’ELF, l’acteur effectivement embarqué et les outils. `controle-ovmf.json` rattache chaque mesure de confiance à l’ouverture précédente. `hotes/` contient les résultats de tests et de rejeu. Les pages de RAM ont été contrôlées directement pendant l’exécution. Le ZIP conserve les constats et adresses du banc sans dump de mémoire.

The ZIP contains thirteen Q35 runs, each with a control record, emulator trace and PCAP. Trace events include controller interrupts and translation errors. The host process termination line is omitted. Construction metadata identifies the loaded kernel and embedded actor, and the OVMF journal links every store opening to its predecessor. Host results are under `hotes/`. RAM was read during execution. The archive retains the observed values without memory dumps.

## Nouvelle campagne de laboratoire / Fresh lab run

Utiliser Darwin ARM64, les outils déjà disponibles du projet et le répertoire privé dédié ci-dessous, initialement absent. La réserve est de 30 Gio. La matrice a utilisé rustc 1.99.1, QEMU 11.1.4, la cible `x86_64-unknown-none`, 384 Mio de RAM et un vCPU sous TCG. La seule fonctionnalité Cargo nécessaire pour ce noyau est `vtd-natif-q35`. Le profil Live passif possède un autre contrat de ligne de commande. Pour les contrôles historiques et les deux hôtes, les procédures existantes s’appliquent. Use a fresh private directory and preserve 30 GiB of free space. The Q35 feature and the passive Live profile have different boot contracts. [Rejeu matériel et tests hôtes / Inventory replay and host tests](../ethernet-vtd-physique/reproduire.md)

```sh
set -eu
umask 077
T=novaOS/tests/vtd_natif
B="$(cd ../OS-build && pwd)/vtd-backend-production"
test ! -e "$B"
mkdir "$B"
df -k "$B"
sh "$T/chargeur.sh" "$ARCHIVE_LIMINE" "$B/limine"
export RUSTC="$(rustup which --toolchain stable rustc)"
for cible in cargo reproduction-cargo; do
  (cd novaOS && CARGO_TARGET_DIR="$B/$cible" rustup run stable cargo build \
      --offline --locked --release --target x86_64-unknown-none -p novaos --features vtd-natif-q35)
  /opt/homebrew/opt/llvm/bin/llvm-objcopy --strip-all \
      "$B/$cible/x86_64-unknown-none/release/novaos" "$B/$cible-portable.elf"
done
cmp "$B/cargo-portable.elf" "$B/reproduction-cargo-portable.elf"
shasum -a 256 "$B/cargo-portable.elf"
```

`ARCHIVE_LIMINE` désigne l’archive source 10.8.5 vérifiée par le lanceur. Chaque image de test contient les notices des tiers, le chargeur et l’ELF final. L’entrée du chargeur lie la configuration et le noyau par BLAKE2b. Cette chaîne Q35 utilise Secure Boot inactif. The loader builder verifies the Limine 10.8.5 source archive. Each test medium carries its third-party notices and a configuration bound to the loaded ELF. These boots use the inactive Secure Boot store. [Source Limine](https://github.com/limine-bootloader/limine/releases/tag/v10.8.5)

Le lanceur s’appuie sur les accords ponctuels préexistants. Pour chaque future campagne autorisée, `NOVAOS_ACCORD_OVMF` doit désigner les accords privés délivrés pour les entrées exactes. L’accord de copie porte sur `copie-execution-a8`, la destination, le SHA 5M, le SHA du firmware et la première image. Chaque ouverture `initialisation-ovmf-a8` lie la destination, le SHA courant de la seule copie, le firmware, le SHA de l’image et le chemin de l’essai. Le validateur consomme chaque accord une fois. Future authorized campaigns require matching private, expiring approvals. One covers creation of the single inactive copy, and one covers each subsequent opening at its current hash. The runner consumes these authorizations. [Validateur / Approval format](../../../scripts/politique_ovmf.py)

```sh
PY=../OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python
for profil in msi msix x2msi x2msix sata xhci nvme sans-unite dmafaute piloteperdu delai initpartielle irqinattendue; do
  cas="preuve$(printf %s "$profil" | tr -d '-')"
  "$PY" -B "$T/banc.py" "$B" "$cas" image --profil "$profil"
  if [ "$profil" = msi ]; then
    "$PY" -B "$T/banc.py" "$B" "$cas" copie --profil "$profil"
  fi
  "$PY" -B "$T/banc.py" "$B" "$cas" vm --profil "$profil"
done
"$PY" -B "$T/banc.py" "$B" cloture retirer
```

Chaque VM prend le verrou partagé, utilise le socketpair du pair et s’arrête au verdict. En cas d’échec, conserver le journal de l’ouverture, contrôler la copie et retirer la banque unique sous verrou à la clôture. L’empreinte intégrale des registres de confiance est vérifiée avant et après l’essai, y compris si l’observation du noyau échoue. Each VM takes the shared lock and uses an isolated socket pair. On failure retain the opening record, inspect the trust checks and retire the single copy at campaign close. Firmware checks also run when guest observation fails.

## Pièces hôtes et archivage / Host records and archiving

Avec le même `B`, générer les entrées nommées ci-dessous. Le rejeu par défaut utilise les fixtures publiques. L’option `--archives-privees` du rejeu permet un rapprochement local avec les ZIP originaux si l’opérateur les détient. Using the same private build directory, generate the following inputs. The host replay defaults to public fixtures, with optional local comparison against the private originals.

```sh
P=novaOS/boot/preparation-a8
E=novaOS/tests/ethernet_pci
python3 -B "$P/hotes.py" "$B/hotes-courtier"
python3 -B "$E/hotes.py" "$B/pilotes-hotes"
python3 -B "$E/vtd_collectes/qualifier.py" "$B/rejeu-livraison"
for cible in aarch64 x86_64; do
  "$RUSTC" --edition=2024 --test --target "$cible-apple-darwin" \
      novaOS/boot/diagnostic-5u/lib.rs -o "$B/tests-$cible"
  "$B/tests-$cible" --test-threads=1 > "$B/tests-resolveur-$cible.txt"
done
python3 -B -c 'import sys; from pathlib import Path; sys.path.insert(0,"novaOS/tests"); import materiel_modeles as m; m.BUILD=Path(sys.argv[1]); m.main()' \
    "$B" > "$B/modeles-hotes.log"
python3 -B "$E/vtd_collectes/preuves.py" novaOS/docs/validation/ethernet-vtd-physique/preuves.tar.gz \
    "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs > "$B/relecture-historique.txt"
python3 -B "$T/archives.py" "$B/preuves.zip" --depuis "$B"
shasum -a 256 "$B/preuves.zip"
```

Le nonce de démarrage, le nombre de notifications IRQ et les SHA successifs du magasin peuvent varier entre campagnes. L’ELF, les droits et les critères de restitution ont leurs contrôles propres. Boot nonces, interrupt notification counts and successive store hashes may vary across campaigns. The ELF, access permissions and page-reuse criteria are independently checked.
