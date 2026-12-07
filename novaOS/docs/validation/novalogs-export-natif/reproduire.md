# Récupération sur Mac · macOS recovery

Pour un support autorisé ultérieurement, attendre l'affichage du verdict de sauvegarde et du numéro BOOT, puis suivre la procédure d'extinction du diagnostic. Le dossier BOOT est visible dans le Finder. Les fichiers FAT ayant des tailles préallouées, employer le lecteur pour retrouver leurs longueurs utiles. Un emplacement interrompu reste réservé. Un refus suivi du QR appelle une récupération optique. Les relevés OEM restent dans le dossier privé choisi par l'opérateur.

For any subsequently approved device, wait for the persistence verdict and BOOT number, then follow the diagnostic shutdown procedure. The BOOT directory is visible in Finder. Use the reader to recover the logical files from their fixed FAT capacities. An interrupted slot stays reserved. After refusal, recover the QR collection. Keep OEM data in the operator's private directory.

Placer le [lecteur autonome](novalogs.pyz) dans le répertoire courant. Ces commandes lisent le volume. Seule l'extraction crée un nouveau dossier sur le Mac. La destination doit être absente et située hors du volume source. Le lecteur utilise Python 3 et la bibliothèque standard. La commande finale vérifie aussi les fichiers logiques v2 avec l'outil macOS. Pour un support 5N/6C, le marqueur historique porte le nom VALIDES.SHA.

Place the [standalone reader](novalogs.pyz) in the current directory. They open the source volume read-only. Extraction creates a new private destination on the Mac. The destination must be absent and outside the source volume. Python 3 and its standard library suffice. The last line also checks the v2 logical files with the macOS utility. A 5N/6C report has the historical VALIDES.SHA marker.

```sh
umask 077
LECTEUR=./novalogs.pyz
python3 -I -B "$LECTEUR" verifier /Volumes/NOVALOGS
python3 -I -B "$LECTEUR" analyser /Volumes/NOVALOGS --boot BOOT0001
python3 -I -B "$LECTEUR" extraire /Volumes/NOVALOGS --boot BOOT0001 --sortie "$HOME/Documents/NovaOS-BOOT0001"
(cd "$HOME/Documents/NovaOS-BOOT0001" && shasum -a 256 -c SHA256SUMS)
```

# Reproduction sur fichiers ordinaires · reproduction on ordinary files

Cette campagne utilise les outils déjà qualifiés de 5E, 5J, 5M, 5Q et 6C. Le banc instrumenté exige les versions archivées du firmware et du témoin TCG, ainsi que l'interface historique de signature pour la seule remise EFI 5Q. Les clés et les images OEM demeurent privées. Une seule banque inactive temporaire sert aux trois démarrages, avec le verrou commun et les contrôles de PK, KEK, db, dbx et de l'original. Les campagnes standard peuvent omettre `--remise`. La comparaison NBD utilise un interpréteur Python 3.11+ et qemu-io. PyFatFS sert au second lecteur de qualification.

The bench requires the qualified 5E, 5J, 5M, 5Q and 6C tools. The instrumented run requires the archived firmware, TCG witness and historical signing interface for the read-only EFI 5Q contract. Keep keys and OEM images private. All three boots share one temporary inactive store under the QEMU lock, with per-boot trust-store checks and final original-store verification. Omit `--remise` for standard-only runs. The NBD check uses Python 3.11+ and qemu-io. PyFatFS is used for the second qualification reader.

```sh
set -eu
umask 077
P=novaOS/boot/novalogs
D=novaOS/docs/validation/novalogs-export-natif
A=novaOS/boot/preparation-a8
B=../OS-build/novalogs-export-natif
Q="$B/verification"
LAB=../OS-worktrees/diagnostic-uefi-phase5e/novaOS/build/phase5e-tools/venv/bin/python
PY311=../OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
: "${LIMINE_ARCHIVE:?archive Limine 10.8.5 qualifiée}"
: "${CLE_RECUS_LABO:?interface historique 5M pour la lecture 5Q}"
export CLE_RECUS_LABO
mkdir -m 700 "$B" "$Q"
sh "$A/chargeur.sh" "$LIMINE_ARCHIVE" "$B/limine"
python3 -B "$A/candidat.py" "$Q/diagnostic" "$B/limine" --novalogs-q35
"$LAB" -B "$P/q35.py" "$Q" --remise
"$LAB" -B "$P/q35.py" "$Q" --refus-materiels
"$LAB" -B "$P/q35.py" "$Q" --refus-recus
xcrun swiftc -module-cache-path "$Q/swift-cache" novaOS/boot/collecte-pci/lire-qr.swift -o "$Q/lire-qr"
"$LAB" -B "$P/q35.py" "$Q" --optique
python3 -B "$P/test_image.py" "$Q/diagnostic.img"
(cd "$D" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/preuves.py" rejouer "$Q/diagnostic.img" "$D/depots-qemu-io.zip" "$D/resultats-media.json"
```

```sh
/usr/bin/arch -arm64 /usr/bin/python3 -B "$P/test_integrite.py"
/usr/bin/arch -x86_64 /usr/bin/python3 -B "$P/test_integrite.py"
export RUSTC="$(rustup which --toolchain stable rustc)"
rustup run stable cargo test --offline --locked --manifest-path "$P/Cargo.toml" --target-dir "$B/tests-cargo" -- --skip trace_de_publication
rustup run stable cargo test --offline --locked --manifest-path "$P/Cargo.toml" --target-dir "$B/tests-cargo" --target x86_64-apple-darwin -- --skip trace_de_publication
rustup run stable cargo test --offline --locked --no-run --message-format=json --manifest-path "$P/Cargo.toml" --target-dir "$B/tests-cargo" > "$B/compilation-tests.jsonl"
PRODUCTEUR="$(python3 -c 'import json,sys; print(next(v["executable"] for l in sys.stdin if (v:=json.loads(l)).get("executable") and v["target"]["name"]=="publication"))' < "$B/compilation-tests.jsonl")"
"$PY311" -B "$P/essai_media.py" "$Q" "$PRODUCTEUR"
# Ce dossier privé de reproduction contient une seule campagne media.
# This fresh private directory contains exactly one media campaign.
set -- "$Q"/qualification-media-*/resultat.img
test "$#" -eq 1
"$LAB" -B "$P/contrelecture.py" "$1" "$Q/resultats-media.json"
"$PY311" -B "$P/pannes_media.py" "$Q" "$1"
python3 -B "$P/emballer_cli.py" "$Q/novalogs.pyz"
cmp "$Q/novalogs.pyz" "$D/novalogs.pyz"
python3 -B novaOS/scripts/generate_abi.py --check
env PATH=/opt/homebrew/opt/openssl@3/bin:/usr/bin:/bin /usr/bin/python3 -B novaOS/boot/live-6c/contrelecture_6c.py verifier novaOS/docs/validation/live-noyau-6c/qualification-native.zip
```

Les tranches compressées contiennent uniquement des octets de Q35. Le rejeu utilise une vue mémoire privée et vérifie l'empreinte finale des 68 Mio sans modifier le fichier source. Les durées et les époques d'un nouvel essai seront différentes. Après vérification, conserver les résultats minimaux et nettoyer uniquement le répertoire privé de reproduction selon AGENTS.md.

The compressed chunks contain only Q35 data. Replay applies them to a private memory view and checks the final 68 MiB digest without changing the input. Timings and boot epochs vary between runs. Retain the minimum verified evidence and clean only the private reproduction directory as specified in AGENTS.md.

## Rejouer la qualification native v2 · reproduce native v2

Avec les outils et le signataire historique du banc isolé, utiliser un nouveau répertoire privé pour la campagne. Reprendre les variables et l’étape de construction de Limine décrites plus haut. Une seule banque inactive temporaire sert à la séquence complète. Chaque VM s’arrête avant la suivante. La qualification refuse un répertoire de résultats déjà rempli. Pour une contrelecture seule, la clé publique du dépôt et l’image initiale ordinaire suffisent avec l’interpréteur du banc.

With the isolated lab tools and historical signer, start a fresh private campaign directory. Use the variables and Limine build step above. All cells share one temporary inactive store. Each VM stops before the next starts. Existing measurements are preserved. Offline verification requires the public key in the repository, the lab Python environment and the initial regular-file image.

```sh
umask 077
Q="$B/qualification-v2"
mkdir -m 700 "$Q"
python3 -B "$A/candidat.py" "$Q/diagnostic" "$B/limine" --novalogs-q35
"$LAB" -B "$P/q35.py" "$Q" --native-v2
"$LAB" -B "$P/verifier_natif.py" archiver "$Q" "$Q/preuves-natives-v2.zip"
"$LAB" -B "$P/verifier_natif.py" verifier "$Q/diagnostic.img" "$Q/preuves-natives-v2.zip"
"$LAB" -B "$P/verifier_natif.py" verifier "$Q/diagnostic.img" "$D/preuves-natives-v2.zip"
```

Le rejeu applique les écritures à une vue mémoire privée et compare le SHA-256 des 68 Mio. Les défis, époques, reçus, données de calibrage et durées changent à chaque campagne. Le SHA initial reste vérifiable. L’archive ne contient que les secteurs nécessaires à la reconstitution, les relevés signés et les observations synthétiques.

Replay applies writes to a private memory view and checks the full 68 MiB digest. Challenges, epochs, receipts, calibration data and timings change on each run. The initial digest can be checked independently. The archive contains only the sectors needed for replay, signed records and synthetic observations.
