#!/bin/sh
# SPDX-License-Identifier: MIT
# Darwin Apple Silicon with the two bare Rust targets and the 6F.1 lab dependencies.
set -eu
root=$(git rev-parse --show-toplevel)
cd "$root"
: "${NOVAOS_TMPDIR:?private campaign directory required}"
scratch=$NOVAOS_TMPDIR
test "$(dirname "$scratch")" = "$(dirname "$root")/tmp"
test "$(df -k "$scratch" | awk 'END {print ($4 >= 31457280)}')" = 1
export TMPDIR="$scratch/" CARGO_NET_OFFLINE=true PYTHONDONTWRITEBYTECODE=1
export RUSTC="$(rustup which --toolchain stable rustc)"
export NOVA_RELAIS_TARGET_DIR="$scratch/relais" CARGO_TARGET_DIR="$scratch/cargo"
export CARGO_TARGET_DIR
mkdir -p "$scratch/frozen" "$scratch/logs"
if ! test -x "$scratch/outils-hotes/aarch64-apple-darwin/release/novafs"; then
    NOVAFS_TARGET=aarch64-apple-darwin CARGO_TARGET_DIR="$scratch/outils-hotes" sh novaFS/lab/run build --offline --bin novafs
fi
mode=${1:-nominal}
case "$mode" in
    historical) feature= ;;
    baseline) feature=novafs-transactions-t3 ;;
    nominal) feature=novafs-transactions-t3-probe ;;
    prepare-death) feature=novafs-transactions-t3-prepare-death ;;
    publication-death) feature=novafs-transactions-t3-death ;;
    *) exit 2 ;;
esac
for target in aarch64-unknown-none-softfloat x86_64-unknown-none; do
    arch=${target%%-*}
    if test "$mode" = historical; then
        if test "$arch" = aarch64; then feature=nsh-novafs-6f; else feature=nsh-novafs-6f1; fi
    fi
    dir="$scratch/frozen/$mode/$arch"
    mkdir -p "$dir"
    (cd novaOS && rustup run stable cargo build --locked --offline --release --features "$feature" --target "$target") >"$scratch/logs/build-$mode-$arch.log" 2>&1 || { tail -35 "$scratch/logs/build-$mode-$arch.log"; exit 1; }
    elf="$CARGO_TARGET_DIR/$target/release/novaos"
    cp "$elf" "$dir/novaos.elf"
    iso="$scratch/$arch-input-usb-nsh-6f-us.iso"
    NOVA_ARCH="$arch" NOVA_KERNEL_ELF="$elf" sh novaOS/scripts/iso.sh input-usb-nsh-6f-us "$iso" >"$scratch/logs/iso-$mode-$arch.log" 2>&1
    if test "$arch" = aarch64; then cp "$iso" "$dir/boot.iso"; fi
    sectors="512 4096"
    if test "$mode" = baseline || test "$mode" = historical; then sectors=512; fi
    for sector in $sectors; do
        python3 -B novaOS/tests/novafs_t3/guest.py "$arch" "$sector" --case "$mode" >"$scratch/logs/$mode-$arch-$sector.log" 2>&1 || { tail -30 "$scratch/logs/$mode-$arch-$sector.log"; exit 1; }
    done
    if test "$mode" = nominal; then
        if test "$arch" = x86_64; then other="disk-first hid-first full"; else other="withdraw full"; fi
        for cell in $other; do
            python3 -B novaOS/tests/novafs_t3/guest.py "$arch" 512 --case "$cell" >"$scratch/logs/$cell-$arch-512.log" 2>&1 || { tail -30 "$scratch/logs/$cell-$arch-512.log"; exit 1; }
        done
        python3 -B novaOS/tests/novafs_t3/guest.py "$arch" 4096 --case full >"$scratch/logs/full-$arch-4096.log" 2>&1 || { tail -30 "$scratch/logs/full-$arch-4096.log"; exit 1; }
    fi
done
