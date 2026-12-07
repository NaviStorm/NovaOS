#!/bin/sh
# SPDX-License-Identifier: MIT
# Work in an isolated Darwin worktree with preinstalled targets and offline crates.
set -eu
root=$(git rev-parse --show-toplevel)
cd "$root"
: "${NOVAOS_TMPDIR:?set a private campaign directory}"
test "$(dirname "$NOVAOS_TMPDIR")" = "$(dirname "$root")/tmp"
test "$(df -k "$NOVAOS_TMPDIR" | awk 'END {print ($4 >= 31457280)}')" = 1
export TMPDIR="$NOVAOS_TMPDIR/" CARGO_TARGET_DIR="$NOVAOS_TMPDIR/target"
export PYTHONDONTWRITEBYTECODE=1 CARGO_NET_OFFLINE=true
prior="$NOVAOS_TMPDIR/prior"
mkdir -p "$prior" "$NOVAOS_TMPDIR/logs"
for i in t1 t2; do
    (cd "novaFS/docs/transactions-natives/$i/evidence" && shasum -a 256 -c SHA256SUMS) > "$prior/$i-sha.log"
done
for arch in arm64 x86_64; do
    arch -"$arch" /usr/bin/python3 -B novaFS/lab/transactions_t1/run.py replay \
        novaFS/docs/transactions-natives/t1/evidence/counterexamples.json > "$prior/t1-$arch.log"
done
for t in aarch64-apple-darwin x86_64-apple-darwin; do
    export NOVAFS_TARGET="$t"
    sh novaFS/lab/run test --offline --features experimental-transactions --lib --test transactions_t2 > "$prior/t2-$t.log" 2>&1
    sh novaFS/lab/run test --offline --features experimental-transactions --test transactions_t3 --test transactions_t3_pressure -- \
        --test-threads=1 --nocapture > "$NOVAOS_TMPDIR/tests-$t.log" 2>&1
done
for target in aarch64-unknown-none-softfloat x86_64-unknown-none; do
    RUSTC="$(rustup which --toolchain stable rustc)" CARGO_TARGET_DIR="$NOVAOS_TMPDIR/stock" \
        rustup run stable cargo check --offline --locked --release --manifest-path novaOS/user/novafs/Cargo.toml \
        --target "$target" > "$NOVAOS_TMPDIR/logs/legacy-service-$target.log" 2>&1
done
python3 -B novaOS/tests/nsh_6f/verify_public.py novaOS/docs/validation/nsh-novafs-6f > "$prior/6f.log"
python3 -B novaOS/tests/nsh_6f1/verify.py novaOS/docs/validation/nsh-novafs-6f1/qualification-6f1.zip > "$prior/6f1.log"
python3 -B novaOS/scripts/controle_api_publiques.py
