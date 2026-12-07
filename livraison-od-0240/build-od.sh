#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$ROOT/livraison-od-0240/paths.sh"
export CARGO_TARGET_DIR="$OD_BUILD/od-cargo"
python3 "$ROOT/livraison-od-0240/exclusive.py" "compilation macOS" cargo build -j 1 --locked --release --manifest-path "$ROOT/components/od/Cargo.toml"
file "$CARGO_TARGET_DIR/release/od"
shasum -a 256 "$CARGO_TARGET_DIR/release/od"
otool -L "$CARGO_TARGET_DIR/release/od"

python3 "$ROOT/livraison-od-0240/artifacts.py" record "$CARGO_TARGET_DIR/release/od"
