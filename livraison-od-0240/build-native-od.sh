#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$ROOT/livraison-od-0240/paths.sh"
export CARGO_TARGET_DIR="$OD_BUILD/od-native"
export RUSTFLAGS="-Crelocation-model=static -Cno-redzone=yes -Clink-arg=-zmax-page-size=4096 -Clink-arg=-T$ROOT/novaOS/user/novafs/service.ld"
export RUSTC="$(rustup which --toolchain stable rustc)"
for TARGET in aarch64-unknown-none-softfloat x86_64-unknown-none; do
 python3 "$ROOT/livraison-od-0240/exclusive.py" "compilation $TARGET" rustup run stable cargo build -j 1 --locked --offline --release --manifest-path "$ROOT/components/od/Cargo.toml" --target "$TARGET"
 file "$CARGO_TARGET_DIR/$TARGET/release/od"
 shasum -a 256 "$CARGO_TARGET_DIR/$TARGET/release/od"
 python3 "$ROOT/livraison-od-0240/artifacts.py" record "$CARGO_TARGET_DIR/$TARGET/release/od"
done
