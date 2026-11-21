#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
export TMPDIR=/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/tmp/
export CARGO_TARGET_DIR="$ROOT/build/od-cargo"
cargo build --locked --release --manifest-path "$ROOT/components/od/Cargo.toml"
file "$CARGO_TARGET_DIR/release/od"
shasum -a 256 "$CARGO_TARGET_DIR/release/od"
otool -L "$CARGO_TARGET_DIR/release/od"
