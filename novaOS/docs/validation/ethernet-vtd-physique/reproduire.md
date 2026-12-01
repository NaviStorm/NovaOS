# Reproduction · Reproduction procedure

Depuis la racine du dépôt sur Darwin ARM64 avec Rosetta, utiliser le rustup stable du projet, Python 3, QEMU, les outils existants et un répertoire neuf sous OS-build. Versions de la campagne : rustc 1.99.1 et QEMU 11.1.4. Les commandes lisent les fixtures publiques par défaut. L'option privée du rejeu accepte uniquement le répertoire local des deux ZIP vérifiés. Aucun fichier de collecte n'est nécessaire au démarrage NovaOS.

Run from the repository root on Apple Silicon with Rosetta and the existing toolchain. Use a new directory in OS-build. The default replay uses only public fixtures. The optional private-directory argument additionally checks the two original archives locally. No external data or firmware image is sent to the guest.

```sh
set -eu
B=$(mktemp -d ../OS-build/vtd-qualif.XXXXXX)
T=novaOS/tests/ethernet_pci
P=novaOS/boot/preparation-a8
V=novaOS/docs/validation/ethernet-vtd-physique
df -k "$B"
python3 -B "$T/vtd_collectes/qualifier.py" "$B/rejeu"
# Rejeu privé facultatif / optional private replay
# python3 -B "$T/vtd_collectes/qualifier.py" "$B/rejeu-prive" --archives-privees ../OS-archives/inventaires-vtd-20261201
python3 -B "$P/hotes.py" "$B/courtier"
python3 -B "$T/hotes.py" "$B/pilotes"
for cible in aarch64-apple-darwin x86_64-apple-darwin; do
    rustup run stable rustc --edition 2024 -Dwarnings --test --target "$cible" \
        novaOS/boot/diagnostic-5u/lib.rs -o "$B/tests-$cible"
    "$B/tests-$cible" --test-threads=1
done
make -C novaOS abi-check
test "$(rg -c '^\[call\.' novaOS/abi/syscalls.toml)" = 48
python3 -B "$T/qemu_82574.py" "$B/paquets" --libs "$B/pilotes/aarch64"
python3 -B "$T/qemu_82574.py" "$B/garde" --libs "$B/pilotes/aarch64" --refus-dma
python3 -B "$T/irq_q35/banc.py" "$B/irq"
python3 -B "$T/vtd_collectes/preuves.py" "$V/preuves.tar.gz" \
    "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
(cd "$V" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/geometrie.py" "$B/candidat.img" --octets 4005560320 --vtd-physique
```

Le banc de paquets emploie une ROM à CPU inerte, le contrôleur émulé et un pair sur socket UNIX privée. Le banc IRQ possède sa propre ROM. Ils prennent le verrou partagé et n'utilisent aucun magasin OVMF. Les preuves archivées des six démarrages du candidat se vérifient hors VM. Le contrôle pixel reconstruit les glyphes de la police de référence depuis le journal et les compare à chaque PPM. Les PCAP du pair, les mots du registre de faute et les écarts SATA sont relus indépendamment.

The active packet and interrupt tests use separate ROMs, the shared QEMU lock and no OVMF variables. The packet peer is a private UNIX socket. Offline verification checks screen pixels against the reference font, compares packet bytes with the independent peer, decodes the recorded fault, and checks SATA counters. The passive EFI boot evidence is independent from these active tests.

Pour reconstruire depuis les sources, fournir l'archive officielle Limine 10.8.5 de SHA-256 `84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d`. Exécuter avec un répertoire de base neuf. Le script de chargeur vérifie l'archive avant extraction. [Limine 10.8.5](https://github.com/limine-bootloader/limine/releases/tag/v10.8.5)

```sh
sh "$P/chargeur.sh" "$ARCHIVE_LIMINE" "$B/limine"
python3 -B "$P/candidat.py" "$B/final" "$B/limine"
python3 -B "$P/support_a8.py" "$B/final/stage" "$B/final.img" --octets 4005560320
cmp "$B/candidat.img" "$B/final.img"
```

Pour reproduire les démarrages ultérieurement, le banc `confinement.py` accepte les actions `preparer`, `mesurer` et `retirer` avec le SHA intégral ci-dessus. Il exige les accords de laboratoire du démarrage, le firmware historique, le répertoire privé et l'environnement Python OVMF du projet. Les six cas de cette campagne sont `mono`, `duo`, `quad`, `discontinu`, `nouveau-irq0` et `efi-inactif`. La copie autorisée a déjà été supprimée. Les essais avec Secure Boot actif et sur PC ne font pas partie de cette procédure.

To reproduce the passive boots in a separately authorized campaign, use the historical OVMF Python environment and `confinement.py` with these six cases, the matching image hash and the usual per-boot validation. Prepare one inactive store and retire it after the last boot. The store for the reported run has been removed. The supplied reconstruction operates on ordinary files.
