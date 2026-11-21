#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
export NOVAOS_TMPDIR=/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/tmp
export TMPDIR="$NOVAOS_TMPDIR/"
export CARGO_TARGET_DIR="$ROOT/build/od-fixture"
export RUSTC="$(rustup which --toolchain stable rustc)"
exec python3 "$ROOT/livraison-od-0240/exclusive.py" "compilation provisionneur fictif OD" rustup run stable cargo build -j 1 --locked --offline --release --manifest-path "$ROOT/livraison-od-0240/lab/Cargo.toml"
