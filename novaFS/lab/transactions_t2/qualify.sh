#!/bin/sh
# SPDX-License-Identifier: MPL-2.0
# Darwin ARM64 with Rosetta, Rust stable and the four targets already installed.
set -eu
unset PYTHONOPTIMIZE
root=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
cd "$root"
if [ "$#" -ne 1 ]; then echo 'Usage: sh qualify.sh NEW_PRIVATE_OUTPUT_DIRECTORY' >&2; exit 2; fi
: "${CARGO_HOME:?private offline Cargo cache required}"
: "${CARGO_TARGET_DIR:?private absolute build directory required}"
case "$CARGO_TARGET_DIR" in /*) ;; *) exit 2;; esac
case "$CARGO_HOME" in /*) ;; *) exit 2;; esac
umask 077
mkdir "$1"
out=$(cd "$1" && pwd -P)
mkdir "$out/tmp" "$out/evidence"
export TMPDIR="$out/tmp" NOVAOS_TMPDIR="$out/tmp" CARGO_NET_OFFLINE=true PYTHONDONTWRITEBYTECODE=1
RUSTC=$(rustup which --toolchain stable rustc)
RUSTDOC=$(rustup which --toolchain stable rustdoc)
export RUSTC RUSTDOC
room() {
    # Reserve 30 GiB plus 2 GiB for this bounded campaign.
    df -k "$out" "$CARGO_TARGET_DIR" "$CARGO_HOME" | awk 'NR>1 && $4 < 33554432 {exit 1}'
}
room
"$RUSTC" -vV > "$out/compiler.log"
/usr/bin/arch -arm64 /usr/sbin/sysctl -n hw.optional.arm64 > "$out/native.log"
/usr/bin/arch -x86_64 /usr/sbin/sysctl -n sysctl.proc_translated > "$out/rosetta.log"
for target in aarch64-unknown-none-softfloat x86_64-unknown-none; do
    room
    (cd novaFS && rustup run stable cargo build --lib --release --locked --offline \
        --features experimental-transactions --target "$target") > "$out/build-$target.log" 2>&1
done
python3 -B novaFS/lab/transactions_t2/interop.py "$out/interop" > "$out/interop.log" 2>&1
cp "$out/interop/evidence/"* "$out/evidence/"
for a in aarch64 x86_64; do
    room
    export NOVAFS_TARGET="$a-apple-darwin"
    novaFS/lab/run test --offline --features experimental-transactions --lib --test transactions_t2 \
        -- --nocapture --test-threads=1 > "$out/test-$a.log" 2>&1
    python3 -B novaFS/lab/p51-validation-suites.py "$a" > "$out/evidence/regression-$a.json"
    novaFS/lab/run build --offline --features experimental-transactions --example t2-measure \
        > "$out/bench-build-$a.log" 2>&1
done
for a in arm64 x86_64; do
    /usr/bin/arch "-$a" /usr/bin/python3 -B novaFS/lab/transactions_t1/run.py replay \
        novaFS/docs/transactions-natives/t1/evidence/counterexamples.json > "$out/replay-$a.log"
done
python3 -B novaOS/scripts/controle_api_publiques.py > "$out/abi.log"
if [ -n "${T2_ARCHIVE_6F:-}" ]; then
    python3 -B novaFS/lab/transactions_t2/archive_6f.py "$T2_ARCHIVE_6F" > "$out/evidence/archive-6f.json"
fi
# Each single-threaded benchmark runs alone among T2 tasks. Host-wide exclusivity is not inferred.
for a in aarch64 x86_64; do
    room
    "$CARGO_TARGET_DIR/$a-apple-darwin/release/examples/t2-measure" > "$out/evidence/measure-$a.json"
done
python3 -B novaFS/lab/transactions_t2/evidence.py "$out"
(cd "$out/evidence" && shasum -a 256 -c SHA256SUMS)
