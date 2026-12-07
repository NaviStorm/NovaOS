# Restitution sur Mac / Recovery on macOS

## Préparer le candidat / Prepare the candidate

Depuis la racine du dépôt. Python 3.11+, outils de ligne de commande Apple, espace disponible de 30 Gio. La commande de reconstruction accepte un nouveau fichier ordinaire. Le SHA désigne l'image entière, y compris les espaces vides et la GPT secondaire. Run from the repository root with Python 3.11+, Apple command-line tools and 30 GiB free. Use a new ordinary file. The digest covers every byte including gaps and the backup GPT.

```sh
D=novaOS/docs/validation/vtd-collecte-descripteurs
P=novaOS/boot/preparation-a8
C=novaOS/boot/collecte-pci
(cd "$D" && shasum -a 256 -c SHA256SUMS)
python3 -B "$C/preuves.py" "$D/preuves-q35.zip"
python3 -B "$P/geometrie.py" --collecte-pci ../OS-build/candidat-collecte-pci.img --octets 4005560320
shasum -a 256 ../OS-build/candidat-collecte-pci.img
```

SHA-256 intégral / full image SHA-256: `8f4cdc1adb67b98208c2fe38527bdcadb2b90830e24187b769d414e99de02a94`.

## Une capture par machine / One capture per machine

| Étape | Français | English |
|---|---|---|
| Avant | Obtenir la validation pour l'essai passif et la préparation éventuelle du support. Employer la même image sur les deux PC, identifier le support, vérifier l'empreinte lue après écriture. Employer le profil STANDARD accepté, câble Ethernet débranché. | Obtain approval for the passive test and any medium preparation. Use the same image on both PCs, identify the medium and verify its full readback digest. Use the approved STANDARD profile with Ethernet disconnected. |
| Filmer | Filmer l'écran depuis un appareil indépendant **avant** de lancer le démarrage ponctuel USB. Cadrer tout l'écran, de face, avec mise au point et exposition stables. Garder lisibles le QR, sa bordure blanche et le compteur. Une page reste affichée environ deux secondes. Un seul passage a lieu. | Start recording from an independent device **before** one-time USB boot. Frame the whole display squarely, keep focus and exposure steady, and include the QR, white margin and counter. Each page is shown for about two seconds in a single pass. |
| Fin | Garder le film jusqu'au retour du journal et du verdict terminal. Photographier le verdict et consigner modèle, nombre de pilotes actifs et conditions d'arrêt. En cas d'écran illisible, d'activation inattendue ou de blocage, appliquer l'arrêt convenu et garder le film partiel. Relever séparément le retour Windows si observé. | Record through the restored journal and terminal verdict. Photograph the verdict and record model, active driver count and shutdown conditions. For an unreadable screen, unexpected activation or stall, use the authorized shutdown procedure and retain the incomplete recording. Record any observed Windows return separately. |
| Restituer | Transférer localement l'original vers une archive privée par PC. Une vidéo peut contenir des reflets, de l'audio ou des données OEM. Décoder hors ligne. Aucun besoin de monter les volumes de la machine examinée. | Transfer the original locally into a separate private folder for each PC. Video may contain reflections, audio and OEM data. Decode offline. Recovery requires no access to the examined machine's volumes. |

Dans zsh sur le Mac, définir les deux variables pour chaque machine. Employer un répertoire privé existant et des noms encore libres. Les outils refusent d'écraser une sortie JSON ou binaire. Les photos de chaque QR peuvent aussi être passées en arguments à Swift. On macOS, set both variables separately for each PC. Use an existing private directory and fresh output names. The tools refuse to overwrite JSON and binary outputs. A set of still photos can also be supplied to Swift.

```sh
set -eu
set -o pipefail
umask 077
: "${FILM:?chemin local du film / local movie path}"
: "${PRIVE:?répertoire privé de cette machine / private directory for this PC}"
C=novaOS/boot/collecte-pci
swift "$C/lire-qr.swift" "$FILM" | python3 -B "$C/relire.py" "$PRIVE/collecte.json"
python3 -B "$C/relire.py" --depuis-json "$PRIVE/collecte.json" "$PRIVE/collecte.bin"
clang -std=c11 -O2 -Wall -Wextra -Werror "$C/rejouer.c" -o "$PRIVE/rejouer"
"$PRIVE/rejouer" < "$PRIVE/collecte.bin"
shasum -a 256 "$PRIVE/collecte.bin"
```

Vérifier le SHA du binaire contre le champ sha256 du JSON, le modèle, budget_epuise, l'étape et la cause, les statuts EFI, les préfixes partiels et le nombre de refus initiaux effectivement rejoués. Si une page manque, essayer d'abord les meilleures images du film original. Un rapport partiel, un code C non nul ou zéro refus rejoué ne prouve aucune cause physique. Une nouvelle collecte nécessite une décision explicite. Check the binary digest against the JSON sha256 field, model, partial-budget flag, step, reason, EFI statuses, partial prefixes and number of initial refusals actually replayed. First try sharper frames from the original recording if a page is missing. A partial report, nonzero C status or zero reproduced refusals does not establish a physical cause. A repeat boot requires a separate decision. [Apple Vision](https://developer.apple.com/documentation/vision/vndetectbarcodesrequest)

## Vérifier hors ligne / Verify offline

Le ZIP contient uniquement des données Q35. Il est possible de refaire le parcours du film jusqu'au binaire et de comparer la RAM au résultat, sans firmware ni VM. Utiliser un répertoire privé neuf dans OS-build, par exemple `PRIVE=$(mktemp -d ../OS-build/lecture-pci.XXXXXX)`, puis les commandes suivantes. The ZIP contains synthetic Q35 data only. With a fresh private OS-build directory these commands repeat the movie-to-RAM comparison without a VM.

```sh
C=novaOS/boot/collecte-pci
D=novaOS/docs/validation/vtd-collecte-descripteurs
unzip -p "$D/preuves-q35.zip" laboratoire/capture.mov > "$PRIVE/q35.mov"
unzip -p "$D/preuves-q35.zip" mono/remise-pci.bin > "$PRIVE/ram.bin"
swift "$C/lire-qr.swift" "$PRIVE/q35.mov" | python3 -B "$C/relire.py" "$PRIVE/q35.json"
python3 -B "$C/relire.py" --depuis-json "$PRIVE/q35.json" "$PRIVE/q35.bin"
cmp "$PRIVE/ram.bin" "$PRIVE/q35.bin"
python3 -B "$C/test_retour.py"
```

## Reproduire la campagne / Reproduce the campaign

Banc historique Q35 TCG, QEMU 11.1.4, Limine 10.8.5 (archive SHA-256 `84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d`), magasin 5M inactif, Rust stable et dépendances Cargo verrouillées, dont qrcodegen-no-heap 1.8.1 sous licence MIT. La fonte reste font8x8. Employer le répertoire privé exact attendu par le banc, les originaux en lecture seule et le verrou commun. Les profils mono et quad capturent les pages à nova_start par GDB/QMP et les pixels au rendu par screendump. Historical prerequisites and lock rules apply. Use the original stores read-only. GDB/QMP reads the handoff at kernel entry, then the monitor records each QR framebuffer. [Prérequis historiques / Existing rig](../vtd-mmio-physique/reproduire.md)

```sh
set -eu
B="$(cd ../OS-build && pwd -P)/vtd-mmio-physique"
P=novaOS/boot/preparation-a8
T=novaOS/tests/vtd_natif
PY=../OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python
: "${ARCHIVE_LIMINE:?source Limine 10.8.5 qualifiée / pinned Limine source}"
test ! -e "$B"
mkdir -m 700 "$B"
df -k "$B"
export PYTHONDONTWRITEBYTECODE=1
for n in final fixtures; do
    if test "$n" = fixtures; then
        sh "$P/chargeur.sh" "$ARCHIVE_LIMINE" "$B/limine-$n" --temoin-collecte
    else
        sh "$P/chargeur.sh" "$ARCHIVE_LIMINE" "$B/limine-$n"
    fi
    python3 -B "$P/candidat.py" "$B/$n" "$B/limine-$n" --collecte-pci
    python3 -B "$P/support_a8.py" "$B/$n/stage" "$B/$n.img" --octets 4005560320
done
sh "$P/hotes_console.sh" "$B" "$B/limine-final"
make -C novaOS abi-check
"$PY" -B "$T/mmio.py" "$B" flatview
"$PY" -B "$T/mmio.py" "$B" copie
trap '"$PY" -B "$T/mmio.py" "$B" retirer' EXIT
"$PY" -B "$T/mmio.py" "$B" candidat mono --serie valide --video --collecte-qr
"$PY" -B "$T/mmio.py" "$B" candidat quad --serie valide --video --collecte-qr --deux-racines
"$PY" -B "$T/mmio.py" "$B" candidat mono --serie valide --video --collecte-qr --fixtures-collecte
"$PY" -B "$T/mmio.py" "$B" candidat efi-inactif --serie valide --video
"$PY" -B "$T/export_collecte.py" "$B"
trap - EXIT
"$PY" -B "$T/mmio.py" "$B" retirer
```

Vérifier les cinq reçus de la série, conserver les preuves synthétiques minimales et retirer les intermédiaires propres à cette reproduction. Les empreintes de ressources virtuelles et les numéros de descripteurs peuvent varier d'une configuration à l'autre. La comparaison de la RAM et des pixels porte sur le même démarrage. Verify all five receipts, preserve minimal evidence and remove private reproduction intermediates. Device values can vary with emulator configuration. Guest memory and rendered bytes must match within each boot.

## Composants qualifiés / Qualified component digests

| Fichier / File | Octets / Bytes | SHA-256 |
|---|---:|---|
| EFI/BOOT/BOOTX64.EFI | 323 584 | `c1fc684a23ce425f81a174ca809337e223640745113d63142f97720163c3da7d` |
| NOVAOS.ELF | 6 317 856 | `1a1f375c60cdf498c8af1fe2cdf2254f046829972bf6aac1d5c7da08df072dfe` |
| Image compacte décompressée / uncompressed compact image | 71 303 168 | `f5b28530dbb8ab17079810b8f537afee6433a1c14f838ef7887c742f12ced279` |

L'image exacte reste disponible dans l'archive privée du projet, sous `OS-archives/vtd-collecte-descripteurs/novaos-collecte-pci-8f4cdc1adb67-4005560320.img` (9 072 Kio alloués lors du relevé). Elle est conservée pour l'éventuel démarrage passif sur autorisation. Réexaminer sa conservation après réception et vérification des deux relevés physiques. The exact sparse image occupies 9,072 KiB in the project's archive. It is retained for a subsequently authorized passive boot and should be reviewed after both physical captures have been verified.
