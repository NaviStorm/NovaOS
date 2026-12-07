# Reproduction sur fichiers ordinaires / Regular-file reproduction

Depuis la racine OS, utiliser le banc macOS existant, Limine 10.8.5, rustup stable, QEMU 11.1.4 et le magasin inactif 5M. Le constructeur vérifie le SHA de l’archive source. La cible de compilation et les supports de laboratoire sont privés, dans OS-build. Conserver une marge suffisante au-dessus de la réserve de 30 Gio. La campagne utilise le verrou QEMU commun. Aucun accès à un périphérique physique.

From the repository root, use the existing pinned lab dependencies, private regular files and shared QEMU lock. The exact disk is generated before the automated menu selection. Verify the available disk budget before the build. Retain the single archived candidate, verified evidence and reproduction parameters after the campaign.

```sh
set -eu
umask 077
A=novaOS/boot/preparation-a8
U=novaOS/boot/novalogs/usb
D=novaOS/docs/validation/vtd-collecte-decodeurs-physiques
B=../OS-build/novalogs-usb-physique
LAB=../OS-worktrees/diagnostic-uefi-phase5e/novaOS/build/phase5e-tools/venv/bin/python
: "${LIMINE_ARCHIVE:?archive Limine 10.8.5}"
test "$(df -k "$B" | tail -1 | awk '{print $4}')" -gt 33554432
Q=$(mktemp -d "$B/photo-XXXXXXXX")
sh "$A/chargeur.sh" "$LIMINE_ARCHIVE" "$Q/limine" --novalogs-usb
python3 -B "$A/candidat.py" "$Q/diagnostic" "$Q/limine" --photo-decodeurs
PATH="/opt/homebrew/opt/llvm/bin:$PATH" "$LAB" -B "$U/qualifier_photo.py" "$Q"
for target in aarch64-apple-darwin x86_64-apple-darwin; do
    for suite in photo_tests mmio_tests registres_tests; do
        rustup run stable rustc --edition 2024 --target "$target" --test "$A/$suite.rs" -o "$Q/$suite-$target"
        "$Q/$suite-$target"
    done
done
make -C novaOS abi-check
test "$(rg -c '^\[call\.' novaOS/abi/syscalls.toml)" = 48
```

Pour comparer deux constructions, répéter la construction dans un deuxième répertoire privé. Comparer les quatre fichiers `stage/` puis les images entières avec `cmp` et `shasum -a 256`. Le 2 décembre, la construction d’archive a utilisé le Python du banc, qui dispose du lecteur de magasins OVMF. Le Python système seul ne dispose pas de ce module. Le binaire invité n’a aucune dépendance Python.

Build the second loader and kernel in an independent directory. Compare PE, ELF, configuration, licences and the full disk. Public evidence can be checked without a VM using ImageMagick, Python and the same 8×8 reference font. To repeat optical decoding, extract the 13 PNGs from the verified ZIP in the private directory and run the existing Vision reader. The archive also includes the decoded records and both original QEMU traces.

```sh
(cd "$D" && shasum -a 256 -c SHA256SUMS)
python3 -B "$A/verifier_photo.py" "$D" "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
unzip -q "$D/traces.zip" 'qr-*.png' -d "$Q/optique"
xcrun swiftc -module-cache-path "$Q/swift-cache" novaOS/boot/collecte-pci/lire-qr.swift -o "$Q/lire-qr"
"$Q/lire-qr" "$Q"/optique/qr-*.png > "$Q/pages.txt"
unzip -p "$D/traces.zip" pages-qr.txt | cmp - "$Q/pages.txt"
```
