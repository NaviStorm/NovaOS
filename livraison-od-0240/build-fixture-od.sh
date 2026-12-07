#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$ROOT/livraison-od-0240/paths.sh"
export CARGO_TARGET_DIR="$OD_BUILD/od-fixture"
export RUSTC="$(rustup which --toolchain stable rustc)"
exec python3 "$ROOT/livraison-od-0240/exclusive.py" "compilation provisionneur fictif OD" rustup run stable cargo build -j 1 --locked --offline --release --manifest-path "$ROOT/livraison-od-0240/lab/Cargo.toml"
