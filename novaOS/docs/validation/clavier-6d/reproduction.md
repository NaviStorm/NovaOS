# Reproduction 6D · Reproducing the keyboard tests

## Contre-lecture publique / Offline verification

Depuis la racine du dépôt, Python 3.11+ relit les traces des remappeurs, les deux matrices de refus, les compteurs de stockage et les percentiles. OpenSSL 3 vérifie les contrats et les signatures du témoin 6C. Les vérifications hors VM utilisent uniquement les pièces publiques. From the repository root, run the following commands to check the published evidence, measurements and original-authority signatures without a running VM or signing key.

```sh
set -eu
t=novaOS/tests/input_6d
p=novaOS/docs/validation/clavier-6d
(cd "$p" && shasum -a 256 -c SHA256SUMS)
python3 -B "$t/proof.py" "$p"
python3 -B novaOS/boot/live-6c/contrelecture_6c.py verifier "$p/temoin-novalogs.zip"
```

Les deux fichiers `*-dma.json.gz` conservent les champs de chaque traduction observée pendant le premier démarrage de chaque série. Le lecteur vérifie RID/StreamID, adresse et cadre de destination, taille de page VT-d ou direction et étage SMMU. Les noms d’objets de l’hôte sont écartés. The compressed records preserve each observed translation from the first timed boot per ISA. The reader independently checks the requester, I/O page, destination and applicable permission or page mask.

## Campagne / Live campaign

Les commandes suivantes utilisent des fichiers ordinaires sur le Mac de laboratoire. Le worktree est placé sous `OS-worktrees`. Chaque banc QEMU prend le verrou partagé. Le volume doit conserver 30 Gio libres. Le constructeur utilise les composants historiques installés du projet, QEMU 11.1.3, EDK II, Rust 1.99.1 avec les deux cibles nues et les deux cibles Darwin, LLVM et xorriso. Les échantillons chronométrés demandent macOS pour la mesure du temps CPU par `ps`. The keyboard requires no signing key. The x86_64 native witness uses the 5J PIO QEMU build and firmware, both checked against fixed hashes. ArmVirt uses the stock ARM UEFI firmware, RAMFB, a dedicated PCIe root and SMMUv3.

```sh
set -eu
t=novaOS/tests/input_6d
export NOVA_WORKTREES="$(dirname "$PWD")"
export NOVAOS_TMPDIR="$(mktemp -d "$NOVA_WORKTREES/tmp/clavier-6d.XXXXXXXX")"
export TMPDIR="$NOVAOS_TMPDIR/" PYTHONDONTWRITEBYTECODE=1
export NOVA_BASE5J="$NOVA_WORKTREES/diagnostic-uefi-phase5j/novaOS/build"
export CARGO_TARGET_DIR="$NOVAOS_TMPDIR/cargo"
for phase in host build controllers native arm wrap guests regression window-test; do
    sh "$t/campagne.sh" "$phase" >"$NOVAOS_TMPDIR/delivery-$phase.log" 2>&1
done
python3 -B "$t/guest.py" "$NOVA_WORKTREES" "$NOVAOS_TMPDIR" "$NOVAOS_TMPDIR/smp.json" \
    --vcpus 4 --case hid-fr --case hid-us
for n in 1 2 3; do
    printf '%s\n' a shift+q alt_r+e :fin | sh "$t/campagne.sh" interactive fr >"$NOVAOS_TMPDIR/operator-$n.log"
    rg -q 'qA€' "$NOVAOS_TMPDIR/operator-$n.log"
done
python3 -B "$t/series.py" "$NOVA_WORKTREES" "$NOVAOS_TMPDIR" "$NOVA_BASE5J"
python3 -B "$t/live.py" "$NOVA_WORKTREES" "$NOVAOS_TMPDIR" "$NOVA_BASE5J" \
    "$CARGO_TARGET_DIR/x86_64-unknown-none/release/novaos" "$NOVAOS_TMPDIR/native-video.json" --case video --samples 3
```

Le témoin positif de stockage est un démarrage indépendant du profil officiel 6C sur une copie neuve de son média de 68 Mio. Pour le reproduire, fournir au processus les références privées historiques `PY_LABO` et `CLE_RECUS_LABO`. Le lecteur 6C valide la clé publique épinglée avant signature. Garder ces références dans l’environnement privé du laboratoire. The storage control uses the original storage-only firmware, plugin and signer. Its four writes and four flushes target the reserved virtual NOVALOGS sectors. Keyboard processes never receive that authority.

```sh
"$PY_LABO" -B "$t/control6c.py" "$NOVAOS_TMPDIR" \
    "$NOVA_WORKTREES/archives-live-noyau-phase6c" "$NOVA_BASE5J"
python3 -B "$t/proof.py" "$NOVAOS_TMPDIR/preuves-publiques" --collect "$NOVAOS_TMPDIR"
python3 -B "$t/proof.py" "$NOVAOS_TMPDIR/preuves-publiques"
```

Pour la contre-lecture historique sur les deux hôtes, voir les [commandes 6C](../../../boot/live-6c/README.md) et le [dossier 6B.1](../../../boot/live-6b/phase-6b1.md). Le dossier de livraison conserve les preuves synthétiques et les binaires de référence dans l’archive durable du projet. À la clôture, vérifier les SHA-256 des copies avant de retirer le temporaire de cette seule campagne. For historical host verification, use the linked original procedures. Verify byte hashes in durable storage and release this campaign’s scratch space after the last QEMU process exits. Keep the 6C and keyboard evidence separately identified.
