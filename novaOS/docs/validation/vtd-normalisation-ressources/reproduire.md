# Reproduction et fiche opérateur / Reproduction and operator card

## Relecture hors connexion / Offline verification

Depuis la racine du dépôt, avec Python 3.11+ et la police du Cargo.lock. Le vérificateur consulte les pixels des captures, les PCAP, la série, QMP, les deux compilations, les décisions comparatives et la chaîne OVMF. Run from the repository root with the pinned font. The historical archives retain their separate provenance.

```sh
set -eu
D=novaOS/docs/validation/vtd-normalisation-ressources
T=novaOS/tests/vtd_natif
P=novaOS/boot/preparation-a8
font=$(ls "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs | head -1)
(cd "$D" && shasum -a 256 -c SHA256SUMS)
python3 -B "$T/archives_normalisation.py" "$D/preuves.zip" "$font"
```

Reconstitution facultative dans **un nouveau fichier ordinaire** avec 30 Gio disponibles. The compact image contains the generic USB ESP and log partition. The generator reconstructs the secondary GPT at the exact end of the medium.

```sh
python3 -B "$P/geometrie.py" --vtd-normalisation ../OS-build/candidat-pci.img --octets 4005560320
shasum -a 256 ../OS-build/candidat-pci.img
```

SHA-256 attendu / expected SHA-256: `43e0dd72f4a46e1123e4cb74caf76813839e8e1d8728377ed43e03ccc76fd7a6`.

## Reconstruction et Q35 / Build and Q35

Requiert Limine 10.8.5, SHA-256 `84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d`, LLVM, les cibles Darwin et NovaOS, Rosetta, OVMF 5M et le verrou commun. Les mesures d’origine utilisent QEMU 11.1.4 et rustc 1.99.1. Only use fresh private OS-build storage and the pinned offline toolchains. The shared bench validates the exact campaign directory. [Banc et prérequis](../vtd-mmio-physique/reproduire.md)

```sh
set -eu
B="$(cd ../OS-build && pwd -P)/vtd-mmio-physique"
P=novaOS/boot/preparation-a8
T=novaOS/tests/vtd_natif
font=$(ls "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs | head -1)
test -r "$font"
PY=../OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python
: "${ARCHIVE_LIMINE:?source Limine 10.8.5 qualifiée}"
test ! -e "$B"
mkdir -m 700 "$B"
df -k "$B"
export PYTHONDONTWRITEBYTECODE=1
export RUSTC="$(rustup which --toolchain stable rustc)"
for n in final reproduction; do
    src="$B/limine-qualifie"
    if test "$n" = reproduction; then src="$B/limine-reproduction"; fi
    sh "$P/chargeur.sh" "$ARCHIVE_LIMINE" "$src"
    python3 -B "$P/candidat.py" "$B/$n" "$src"
    python3 -B "$P/support_a8.py" "$B/$n/stage" "$B/$n.img" --octets 4005560320
done
cmp "$B/final.img" "$B/reproduction.img"
python3 -B "$P/support_a8.py" "$B/final/stage" "$B/compact.img"
"$PY" -B "$T/mmio.py" "$B" flatview
python3 -B "$P/candidat.py" "$B/temoin" "$B/limine-qualifie" --temoin-q35 "$B/aperture-q35.bin"
python3 -B "$P/support_a8.py" "$B/temoin/stage" "$B/temoin.img" --octets 4005560320
sh "$P/hotes_console.sh" "$B" "$B/limine-qualifie" > "$B/hotes.txt"
sh "$P/comparer_ressources.sh" "$B"
src="$B/limine-qualifie"
/usr/bin/clang -arch arm64 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all \
    -fshort-wchar -Wno-unused-function -I"$src/picoefi/inc" -I"$src/common/protos" \
    "$P/test_ressources_efi.c" -o "$B/ressources-sanitise"
"$B/ressources-sanitise" > "$B/sanitise.txt" 2>&1
echo 'ARM64 ASan + UBSan (fatal), test_ressources_efi : exit 0' >> "$B/sanitise.txt"
make -C novaOS abi-check > "$B/abi.txt"
python3 -B "$T/mcfg_collectes.py" ../OS-archives/inventaires-vtd-20261201 > "$B/mcfg.json"
(cd novaOS && CARGO_TARGET_DIR="$B/cargo-arm" rustup run stable cargo build --locked --offline \
    --release --target aarch64-unknown-none-softfloat -p novaos)
sh "$T/chargeur.sh" "$ARCHIVE_LIMINE" "$B/limine"
"$PY" -B "$T/acs_q35.py" "$B"
"$PY" -B "$T/mmio.py" "$B" copie
trap '"$PY" -B "$T/mmio.py" "$B" retirer' EXIT
for cas in mono quad discontinu nouveau-irq0 efi-inactif; do
    "$PY" -B "$T/mmio.py" "$B" candidat "$cas" --serie livraison --video
done
"$PY" -B "$T/mmio.py" "$B" temoin quad --serie livraison --video
for profil in port nsh; do
    feature=vtd-natif-q35
    if test "$profil" = nsh; then feature=vtd-nsh-q35; fi
    (cd novaOS && CARGO_TARGET_DIR="$B/cargo" rustup run stable cargo build --locked --offline \
        --release --target x86_64-unknown-none -p novaos --features "$feature")
    "$PY" -B "$T/mmio.py" "$B" "$profil" --serie normalisation
done
trap - EXIT
"$PY" -B "$T/mmio.py" "$B" retirer
python3 -B "$T/archives_normalisation.py" "$B/preuves.zip" "$font" --depuis "$B"
```

Le profil mono précède la mesure de la première instruction pour alimenter les adresses de calibration. Le banc vérifie de nouveau le code du PE et la table EFI à l’adresse interceptée. Treize ouvertures comprennent la mise au point d’origine. Une reproduction directe a moins d’ouvertures. Les temps et les octets des captures qui affichent ces temps varient. En cas d’échec, conserver le motif et le reçu de retrait puis vérifier les originaux. Les lectures des ZIP matériels privés sont facultatives pour la relecture des preuves publiées. Pour reproduire le paquet de preuves sans accès privé, employer le mcfg.json publié après vérification de son empreinte.

The single-CPU run supplies calibration before EFI entry observation. The debugger independently checks the executable and EFI system table there. The original thirteen openings include development runs. A direct replay uses fewer. The archive verifier can run offline without private files. To build a new evidence package from public inputs, copy the verified public MCFG projection from the previous report. Validate the new evidence before removing owned temporary outputs.

## Critères opérateur / Operator criteria

| Moment | Français | English |
|---|---|---|
| Autorisation et support | Demander une décision MOA distincte pour un démarrage passif sur chacun des deux PC. Employer le candidat commun ci-dessus. Identifier le support, vérifier taille et SHA de la source, utiliser le profil STANDARD accepté. | Obtain separate passive-test authorization for each PC. Identify the medium, verify source size and full hash, and use the accepted STANDARD profile. |
| Observations | Relever l’état PCIEXBAR et sa base, la fenêtre MCFG, le statut de collecte EFI, la première incohérence si présente, les identités ECAM et chaque DRHD séparément. Distinguer une valeur nulle réellement lue d’une lecture refusée. Photographier le verdict et le nombre de pilotes actifs. | Record decoder base and extent, inventory status, ECAM identities and each DRHD. Distinguish a measured zero from a refused read. Photograph the visible verdict and driver count. |
| Arrêt | Conserver le câble Ethernet débranché. Arrêter en cas d’origine ambiguë, d’activation, de demande inattendue, de blocage ou de surface illisible. Extinction locale suivant le scénario accepté. Consigner séparément les contrôles du support et du retour Windows effectivement réalisés. | Keep Ethernet disconnected. Abort on ambiguous origin, activation, unexpected request, stall or illegible display. Use the approved local shutdown procedure and record which medium and Windows checks were performed. |
| En cas de refus identique | Conserver le refus. Si les valeurs demeurent insuffisantes, une capture autorisée du descripteur brut avec sa provenance permettrait de départager les hypothèses. Le prochain essai proposé porte sur ce correctif fonctionnel. | Preserve the refusal. If values remain unreadable, a separately authorized raw descriptor with provenance would distinguish the remaining hypotheses. The proposed trial concerns the functional correction. |
