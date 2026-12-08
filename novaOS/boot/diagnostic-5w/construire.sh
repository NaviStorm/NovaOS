#!/bin/sh
set -eu
# Valider la racine qui fournira réellement les chemins relatifs à Cargo.
root=$(CDPATH= cd -- "$(dirname "$0")/../../.." && pwd -P)
test "$(pwd -P)" = "$root" || { echo "Depuis la racine de l’assemblage NovaOS" >&2; exit 1; }
python3 -B "$root/components/novacoreutils.py" check
: "${NOVAOS_TMPDIR:?répertoire temporaire NovaOS requis}"
export TMPDIR="$NOVAOS_TMPDIR/" RUSTC="$(rustup which --toolchain stable rustc)"
export RUSTFLAGS="--remap-path-prefix=$PWD=/nova --remap-path-prefix=$HOME/.cargo=/cargo --remap-path-prefix=$HOME/.rustup=/rustup -C link-arg=/timestamp:0 -C link-arg=/debug:none"
exec rustup run stable cargo build --features efi --offline --locked --release --target x86_64-unknown-uefi --manifest-path novaOS/boot/diagnostic-5w/Cargo.toml --target-dir "${1:-novaOS/build/5w/rust}"
