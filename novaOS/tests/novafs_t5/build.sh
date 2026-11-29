#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(git rev-parse --show-toplevel)
cd "$root"
: "${NOVAOS_TMPDIR:?}"
test "$(dirname "$NOVAOS_TMPDIR")" = "$(dirname "$root")/tmp"
test "$(df -k "$NOVAOS_TMPDIR" | awk 'END {print ($4 >= 31457280)}')" = 1
export TMPDIR="$NOVAOS_TMPDIR/" PYTHONDONTWRITEBYTECODE=1 CARGO_NET_OFFLINE=true
export CARGO_TARGET_DIR="$NOVAOS_TMPDIR/cargo" NOVA_RELAIS_TARGET_DIR="$NOVAOS_TMPDIR/relais"
RUSTC=$(rustup which --toolchain stable rustc)
export RUSTC
case "${1:-nominal}" in
    nominal) variant=nominal; feature=novafs-transactions-t5-probe ;;
    cuts) variant=cuts; feature=novafs-t5-cut ;;
    costs) variant=costs; feature=novafs-t5-cost ;;
    *) exit 2 ;;
esac
for target in aarch64-unknown-none-softfloat x86_64-unknown-none; do
    arch=${target%%-*}
    out="$NOVAOS_TMPDIR/frozen/$variant/$arch"
    mkdir -p "$out"
    (cd novaOS && rustup run stable cargo build --release --locked --offline --features "$feature" --target "$target")
    cp "$CARGO_TARGET_DIR/$target/release/novaos" "$out/novaos.elf"
    if test "$arch" = aarch64; then
        NOVA_ARCH=$arch NOVA_KERNEL_ELF="$out/novaos.elf" sh novaOS/scripts/iso.sh input-usb-nsh-6f-us "$out/boot.iso"
    fi
done
