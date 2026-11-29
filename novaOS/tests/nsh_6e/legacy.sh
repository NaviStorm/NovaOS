#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
cd "$root"
: "${NOVAOS_TMPDIR:?private campaign directory}"
export TMPDIR="$NOVAOS_TMPDIR/" CARGO_NET_OFFLINE=true PYTHONDONTWRITEBYTECODE=1
export RUSTC="$(rustup which --toolchain stable rustc)"
export NOVA_RELAIS_TARGET_DIR="$NOVAOS_TMPDIR/relais"
CARGO_TARGET_DIR="$NOVAOS_TMPDIR/outils-hotes" NOVAFS_TARGET=aarch64-apple-darwin novaFS/lab/run build --offline --bin novafs
for target in aarch64-unknown-none-softfloat x86_64-unknown-none; do
    df -Pk "$TMPDIR" | awk 'END {exit ($4 < 31*1024*1024)}'
    export CARGO_TARGET_DIR="$NOVAOS_TMPDIR/ordinary" NOVA_ARCH="${target%%-*}"
    (cd novaOS && rustup run stable cargo build --offline --locked --release --target "$target")
    NOVA_KERNEL_ELF="$CARGO_TARGET_DIR/$target/release/novaos" python3 -B novaOS/tests/nsh_6e/legacy.py "$NOVA_ARCH"
done
