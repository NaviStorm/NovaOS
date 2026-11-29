#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
cd "$root"
: "${NOVAOS_TMPDIR:?private campaign directory required}"
case "$(cd "$NOVAOS_TMPDIR" && pwd -P)" in "$(cd .. && pwd -P)"/tmp/*) ;; *) exit 2;; esac
export TMPDIR="$NOVAOS_TMPDIR/" CARGO_NET_OFFLINE=true PYTHONDONTWRITEBYTECODE=1
export CARGO_TARGET_DIR="$NOVAOS_TMPDIR/cargo" NOVA_RELAIS_TARGET_DIR="$NOVAOS_TMPDIR/relais"
export RUSTC="$(rustup which --toolchain stable rustc)"
case "${1:-6f}" in
    6f) feature=nsh-novafs-6f ;;
    6f1) feature=nsh-novafs-6f1 ;;
    *) exit 2 ;;
esac
for target in aarch64-unknown-none-softfloat x86_64-unknown-none; do
    df -Pk "$TMPDIR" | awk 'END {exit ($4 < 31*1024*1024)}'
    (cd novaOS && rustup run stable cargo build --offline --locked --release --target "$target" --features "$feature")
    arch=${target%%-*}
    for profile in input-usb-nsh-6f-us input-hid-nsh-6f-us input-usb-nsh-us input-usb-us input-usb-fr input-hid-us; do
        NOVA_ARCH="$arch" NOVA_KERNEL_ELF="$CARGO_TARGET_DIR/$target/release/novaos" \
            sh novaOS/scripts/iso.sh "$profile" "$NOVAOS_TMPDIR/$arch-$profile.iso"
    done
done
