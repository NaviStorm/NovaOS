#!/bin/sh
# SPDX-License-Identifier: MIT
# Build the service fault fixtures and the uninstrumented recovery service.
set -eu
root=$(git rev-parse --show-toplevel)
cd "$root"
: "${NOVAOS_TMPDIR:?private T4 directory required}"
test "$(dirname "$NOVAOS_TMPDIR")" = "$(dirname "$root")/tmp"
test "$(df -k "$NOVAOS_TMPDIR" | awk 'END {print ($4 >= 33554432)}')" = 1
export TMPDIR="$NOVAOS_TMPDIR/" CARGO_NET_OFFLINE=true PYTHONDONTWRITEBYTECODE=1
export CARGO_TARGET_DIR="$NOVAOS_TMPDIR/cargo" NOVA_RELAIS_TARGET_DIR="$NOVAOS_TMPDIR/relais"
RUSTC=$(rustup which --toolchain stable rustc)
export RUSTC
mkdir -p "$NOVAOS_TMPDIR/logs"
for feature in "$@"; do
    case "$feature" in
        novafs-t4-exit-f1|novafs-t4-exit-f2|novafs-t4-flight|novafs-t4-replay|novafs-t4-relay-f1|novafs-t4-relay-f2|novafs-transactions-t3|novafs-transactions-t3-death) ;;
        *) exit 2 ;;
    esac
    for target in aarch64-unknown-none-softfloat x86_64-unknown-none; do
        arch=${target%%-*}
        out="$NOVAOS_TMPDIR/frozen/$feature/$arch"
        mkdir -p "$out"
        (cd novaOS && rustup run stable cargo build --locked --offline --release --features "$feature" --target "$target") >"$NOVAOS_TMPDIR/logs/build-$feature-$arch.log" 2>&1 || { tail -30 "$NOVAOS_TMPDIR/logs/build-$feature-$arch.log"; exit 1; }
        cp "$CARGO_TARGET_DIR/$target/release/novaos" "$out/novaos.elf"
        if test "$arch" = aarch64; then
            NOVA_ARCH="$arch" NOVA_KERNEL_ELF="$out/novaos.elf" sh novaOS/scripts/iso.sh input-usb-nsh-6f-us "$out/boot.iso" >"$NOVAOS_TMPDIR/logs/iso-$feature-$arch.log" 2>&1
        fi
    done
done
