#!/bin/sh
# Private Cargo target and ordinary image files. No disk devices.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
cd "$root"
: "${NOVAOS_TMPDIR:?private existing directory for this campaign}"
case "$(cd "$NOVAOS_TMPDIR" && pwd -P)" in "$(cd .. && pwd -P)"/tmp/*) ;; *) exit 2;; esac
export TMPDIR="$NOVAOS_TMPDIR/" CARGO_NET_OFFLINE=true PYTHONDONTWRITEBYTECODE=1
export CARGO_TARGET_DIR="$NOVAOS_TMPDIR/cargo" NOVA_RELAIS_TARGET_DIR="$NOVAOS_TMPDIR/relais"
export RUSTC="$(rustup which --toolchain stable rustc)"
for target in aarch64-unknown-none-softfloat x86_64-unknown-none; do
    df -Pk "$TMPDIR" | awk 'END {exit ($4 < 31*1024*1024)}'
    (cd novaOS && rustup run stable cargo build --offline --locked --release --target "$target" --features nsh-hid-6e)
    for profile in usb-nsh-fr usb-nsh-us hid-nsh-us usb-fr; do
        arch=${target%%-*}
        NOVA_ARCH="$arch" NOVA_KERNEL_ELF="$CARGO_TARGET_DIR/$target/release/novaos" \
            sh novaOS/scripts/iso.sh "input-$profile" "$NOVAOS_TMPDIR/$arch-input-$profile.iso"
    done
done
