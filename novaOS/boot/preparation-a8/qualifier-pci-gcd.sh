#!/bin/sh
# SPDX-License-Identifier: MIT
# Racine neuve sous OS-build/novalogs-usb-physique ; archive Limine et Python
# du banc existant en lecture seule. Les bancs VM prennent le verrou commun.
set -eu
umask 077
test "$#" -eq 3
a=$(CDPATH= cd -- "$(dirname "$0")" && pwd -P)
nova=$(cd "$a/../.." && pwd -P)
parent=$(cd "$(dirname "$1")" && pwd -P)
build=$(cd "$nova/../../OS-build/novalogs-usb-physique" && pwd -P)
case "$parent/" in "$build/"*) ;; *) exit 2 ;; esac
q="$parent/$(basename "$1")"
archive=$2
lab=$3
test -f "$archive" && test -x "$lab"
test "$(df -k "$parent" | awk 'END {print $4}')" -gt 41943040
python3 -B "$a/test_pixels_regression.py"
mkdir -m 700 "$q"
mkdir "$q/hotes" "$q/arm"
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"

sh "$a/chargeur.sh" "$archive" "$q/limine" --novalogs-usb >"$q/chargeur.log" 2>&1
python3 -B "$a/candidat.py" "$q/diagnostic" "$q/limine" --photo-decodeurs >"$q/candidat.log" 2>&1
cp "$a/inventaire.h" "$q/hotes/nova_a8.h"
for h in ressources_mmio collecte_pci normalisation_pci observations_pcie; do
    cp "$a/$h.h" "$q/hotes/nova_$h.h"
done
for arch in arm64 x86_64; do
    target=x86_64-apple-darwin
    if test "$arch" = arm64; then target=aarch64-apple-darwin; fi
    /usr/bin/clang -arch "$arch" -O2 -Wall -Wextra -Werror -Wno-unused-function -fshort-wchar \
        -I"$q/hotes" -I"$q/limine/picoefi/inc" "$a/test_ressources_efi.c" -o "$q/hotes/efi-$arch"
    "$q/hotes/efi-$arch"
    /usr/bin/clang -std=c11 -arch "$arch" -O2 -Wall -Wextra -Werror \
        "$a/test_observations_pcie.c" -o "$q/hotes/lectures-$arch"
    "$q/hotes/lectures-$arch"
    echo "EFI lectures $arch OK" >"$q/hotes/lectures-$arch.log"
    CARGO_TARGET_DIR="$q/console-cargo" RUSTDOC="$(rustup which --toolchain stable rustdoc)" \
        rustup run stable cargo test --offline --locked --target "$target" \
        --manifest-path "$nova/tests/console_rapport/Cargo.toml" -- --nocapture \
        >"$q/hotes/console-$target.log" 2>"$q/hotes/console-$target-build.log"
    echo "EFI $arch OK" >"$q/hotes/efi-$arch.log"
    rustup run stable rustc --edition 2024 --target "$target" --test \
        --cfg 'feature="live-admission-a8"' "$a/suivi_inventaire_tests.rs" -o "$q/hotes/suivi-$arch"
    "$q/hotes/suivi-$arch" >"$q/hotes/suivi-$arch.log"
    rustup run stable rustc --edition 2024 --target "$target" "$a/annexe_optique_tests.rs" -o "$q/hotes/export-$arch"
    "$q/hotes/export-$arch" >"$q/hotes/export-$arch.bin"
    NOVA_ANNEXE="$q/hotes/export-$arch.bin" python3 -B "$nova/boot/collecte-pci/test_retour.py" >"$q/hotes/optique-$arch.log" 2>&1
    for suite in remise photo mmio registres parcours_natif heritage annexe_optique; do
        rustup run stable rustc --edition 2024 --target "$target" --test "$a/${suite}_tests.rs" \
            -o "$q/hotes/$suite-$arch" 2>"$q/hotes/$suite-$arch-build.log"
        NOVA_ANNEXE_PEG="$q/hotes/peg-$arch.bin" "$q/hotes/$suite-$arch" >"$q/hotes/$suite-$arch.log"
    done
    python3 -B "$nova/boot/collecte-pci/verifier_lecture_cpu.py" "$q/hotes/peg-$arch.bin"
done
cmp "$q/hotes/peg-arm64.bin" "$q/hotes/peg-x86_64.bin"
cmp "$q/hotes/export-arm64.bin" "$q/hotes/export-x86_64.bin"
make -C "$nova" abi-check >"$q/hotes/abi.log"
test "$(rg -c '^\[call\.' "$nova/abi/syscalls.toml")" = 48
echo '48 selecteurs' >>"$q/hotes/abi.log"

cd "$nova"
export RUSTC="$(rustup which --toolchain stable rustc)" CARGO_TARGET_DIR="$q/arm-cargo"
rustup run stable cargo build --offline --locked --release --target aarch64-unknown-none-softfloat \
    -p novaos >"$q/arm-build.log" 2>&1
elf="$q/arm-cargo/aarch64-unknown-none-softfloat/release/novaos"
sh "$a/armvirt-smp.sh" "$q/arm" "$archive" "${ARM_FAT_PYTHON:-$lab}" "$elf" >"$q/arm-preparation.log" 2>&1
"$lab" -B "$a/regression_arm.py" "$q/arm" "$q/arm/arm-smp.iso" --elf "$elf" --gic 2 >"$q/arm-test.log" 2>&1
"$lab" -B "$nova/boot/novalogs/usb/qualifier_photo.py" "$q" --r02 \
    --haute --cas standard qr mono six huit ancien_fragment standard_fragment qr_fragment standard_haut qr_haut qr_brut >"$q/q35.log" 2>"$q/q35-erreurs.log"
run=$(cat "$q/q35.log")
xcrun swiftc -module-cache-path "$q/swift-cache" "$nova/boot/collecte-pci/lire-qr.swift" -o "$q/lire-qr"
for cas in qr qr_fragment qr_haut qr_brut; do
    "$q/lire-qr" "$run/$cas"/qr-*.png >"$q/pages-$cas.txt"
    python3 -B "$nova/boot/collecte-pci/relire.py" "$q/$cas.json" <"$q/pages-$cas.txt"
    python3 -B "$nova/boot/collecte-pci/relire.py" "$q/$cas.bin" --depuis-json "$q/$cas.json"
done
