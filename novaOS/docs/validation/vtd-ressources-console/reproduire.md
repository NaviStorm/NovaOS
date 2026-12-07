# Reproduction et fiche opérateur / Reproduction and operator card

## Relecture hors VM / Offline verification

Depuis la racine du dépôt avec Python 3.11 ou ultérieur et la police du Cargo.lock. Le vérificateur utilise les images réelles du scanout QEMU, les journaux série, le protocole framebuffer Limine à nova_start, les compteurs SATA, les captures réseau, les relevés QMP et le reçu de retrait OVMF. Il recalcule les pixels et conserve le contre-exemple VGA. Run from the repository root with Python 3.11+ and the pinned font. This check reads the archive independently of a running VM.

```sh
set -eu
D=novaOS/docs/validation/vtd-ressources-console
T=novaOS/tests/vtd_natif
P=novaOS/boot/preparation-a8
(cd "$D" && shasum -a 256 -c SHA256SUMS)
python3 -B "$T/archives_console.py" "$D/preuves.zip" \
    "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
```

Les ZIP ACPI privés, si disponibles, permettent de vérifier séparément les deux MCFG sans publier leurs champs OEM. To replay the two private ACPI inventories in place, run:

```sh
python3 -B "$T/mcfg_collectes.py" ../OS-archives/inventaires-vtd-20261201
```

Reconstitution facultative dans un fichier ordinaire **neuf**, sur un volume de travail approprié. Le résultat attendu est `5abd30d5642146e9cebed5d372f562ec8c47e6257ad88d8cac5eb892e4497046`. The output is a new regular, sparse file with the exact geometry of the candidate. Verify its full hash.

```sh
python3 -B "$P/geometrie.py" --vtd-console ../OS-build/candidat-console.img --octets 4005560320
shasum -a 256 ../OS-build/candidat-console.img
```

## Reconstruction et nouveaux essais / Build and new runs

Les prérequis matériels, versions, archives Limine, firmware et verrou sont ceux du banc MMIO précédent. Une reproduction de la campagne utilise une racine neuve et une seule copie inactive. L’exporteur prend les modes depuis le résultat de la première VM. Les demandes de modes spécifiques changent uniquement le fichier de configuration et sa liaison cryptographique au PE. Le noyau reste identique. Pour la livraison, les modes ne sont pas imposés. The following commands build in an empty private OS-build directory and use the shared QEMU lock. Observe the 30 GiB reserve and check the archive before cleaning owned intermediates. [Prérequis du banc / Bench requirements](../vtd-mmio-physique/reproduire.md)

```sh
set -eu
base=$(pwd)
B="$base/../OS-build/vtd-mmio-physique"
PY="$base/../OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
P="$base/novaOS/boot/preparation-a8"
T="$base/novaOS/tests/vtd_natif"
: "${ARCHIVE_LIMINE:?source archive Limine 10.8.5}"
test ! -e "$B"
mkdir -m 700 "$B"
B=$(cd "$B" && pwd -P)
df -k "$B"
sh "$P/chargeur.sh" "$ARCHIVE_LIMINE" "$B/limine-qualifie"
sh "$P/chargeur.sh" "$ARCHIVE_LIMINE" "$B/limine-repro-bar"
for n in final reproduction; do
    chargeur="$B/limine-qualifie"
    if test "$n" = reproduction; then chargeur="$B/limine-repro-bar"; fi
    python3 -B "$P/candidat.py" "$B/$n" "$chargeur"
    python3 -B "$P/support_a8.py" "$B/$n/stage" "$B/$n.img" --octets 4005560320
done
cmp "$B/final.img" "$B/reproduction.img"
python3 -B "$P/support_a8.py" "$B/final/stage" "$B/compact.img"
"$PY" -B "$T/mmio.py" "$B" flatview
python3 -B "$P/candidat.py" "$B/temoin" "$B/limine-qualifie" --temoin-q35 "$B/aperture-q35.bin"
python3 -B "$P/support_a8.py" "$B/temoin/stage" "$B/temoin.img" --octets 4005560320
sh "$P/hotes_console.sh" "$B" "$B/limine-qualifie" > "$B/hotes-final.txt"
make -C novaOS abi-check > "$B/abi.txt"
(cd novaOS && RUSTC="$(rustup which --toolchain stable rustc)" CARGO_TARGET_DIR="$B/cargo-arm" \
    rustup run stable cargo build --locked --offline --release --target aarch64-unknown-none-softfloat -p novaos)
"$PY" -B "$T/mmio.py" "$B" copie
trap '"$PY" -B "$T/mmio.py" "$B" retirer' EXIT
for n in mono duo quad discontinu nouveau-irq0 efi-inactif; do
    "$PY" -B "$T/mmio.py" "$B" candidat "$n" --serie bar --video
done
"$PY" -B "$T/mmio.py" "$B" temoin quad --serie bar --video
"$PY" -B "$T/matrice_console.py" "$B"
trap - EXIT
"$PY" -B "$T/mmio.py" "$B" retirer
python3 -B "$T/archives_console.py" "$B/preuves.zip" \
    "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs --depuis "$B"
```

Les scénarios de mise au point expliquent les 84 ouvertures du magasin historique de cette campagne. Une reproduction directe exécute seulement les profils finaux. Les compteurs temporels et les empreintes des journaux peuvent donc varier. The shipped image is reproducible. Live latencies, firmware-store opening counts and screenshot hashes containing timing values can differ between campaigns.

## Essai physique distinct / Separate physical test

| Étape | Fiche française | English operator card |
|---|---|---|
| Autorisation | Demander à la MOA un essai **passif** distinct par PC. Identifier le support USB et vérifier le SHA-256 intégral de l’image source. Consigner ce qui a été fait | Obtain separate passive-test authorization for each PC. Identify the USB medium and verify the full source-image SHA-256. Record each check performed |
| Démarrage | Employer le démarrage USB ponctuel et le profil STANDARD accepté, sans changement du firmware. Aucun branchement Ethernet. Arrêter en cas d’origine ambiguë, de demande inattendue, de pilote actif, de corruption visuelle empêchant le relevé ou de blocage | Use the one-time USB selection and the accepted STANDARD profile. Stop on ambiguous origin, unexpected action, active driver, unreadable screen or stall. Keep Ethernet disconnected |
| Relevé obligatoire | Photographier l’écran, y compris « Surface », « Ressources EFI » avec étape/BDF/détail/statut, « Descripteur EFI » si présent, « Pont EFI » et ses deux valeurs brutes, « Decodeur EFI », ECAM, lignes DRHD, conflit HPET, nombre de pilotes actifs et verdict. Si un champ est invisible, le consigner | Photograph the actual resolution, first failing firmware operation and its BDF/detail/status, descriptor reason if present, raw PCIEXBAR/MCHBAR, decoder, native ECAM, DRHDs, HPET, active drivers and verdict. Mark missing or unreadable fields explicitly |
| Attribution | Pour le MSI, distinguer les deux unités. Pour le Dynabook, distinguer les quatre unités et la plage de 89 bus. Une lecture du pont avant EBS, une lecture ECAM après EBS et une lecture des registres VT-d sont trois résultats indépendants | Distinguish each of the MSI’s two units and the Dynabook’s four, including its 89-bus range. Record pre-EBS bridge reads, post-EBS ECAM reads and VT-d register reads separately |
| Fin | Extinction locale suivant le scénario accepté. Le SHA intégral du support après écriture et la vérification du retour Windows sont facultatifs pour le passif. Consigner chaque contrôle omis ou non communiqué. Aucun changement de droit matériel | Use the accepted local shutdown procedure. Full post-write USB hashing and a verified return to Windows are optional for passive trials. Record omitted or unreported checks. Physical network admission remains closed |
