#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$ROOT/livraison-od-0240/paths.sh"
if [ "${1:-}" != --locked ]; then
 exec python3 "$ROOT/livraison-od-0240/exclusive.py" 'Non-régression des clients IPC et documentaire' sh "$0" --locked
fi
export CARGO_PKG_VERSION=0.20.0
for test in pipe_partial_client documentation_catalogue; do
 rustup run stable rustc --edition 2024 --test -A dead_code "$ROOT/novaOS/tests/$test.rs" -o "$OD_BUILD/$test"
 "$OD_BUILD/$test"
done
python3 "$ROOT/novaOS/tests/abi_registre.py"
python3 "$ROOT/novaOS/tests/ipc_memory_test.py"
export CARGO_TARGET_DIR="$OD_BUILD/exec-client-tests"
rustup run stable cargo test -j 1 --offline --locked --manifest-path "$ROOT/components/exec-client/Cargo.toml"
