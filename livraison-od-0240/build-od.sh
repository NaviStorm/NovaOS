#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
export NOVAOS_TMPDIR=/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/tmp
export TMPDIR="$NOVAOS_TMPDIR/"
export CARGO_TARGET_DIR="$ROOT/build/od-cargo"
python3 "$ROOT/livraison-od-0240/exclusive.py" "compilation macOS" cargo build -j 1 --locked --release --manifest-path "$ROOT/components/od/Cargo.toml"
file "$CARGO_TARGET_DIR/release/od"
shasum -a 256 "$CARGO_TARGET_DIR/release/od"
otool -L "$CARGO_TARGET_DIR/release/od"

python3 "$ROOT/livraison-od-0240/artifacts.py" record "$CARGO_TARGET_DIR/release/od"
