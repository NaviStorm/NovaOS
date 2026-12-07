#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(git rev-parse --show-toplevel)
cd "$root"
: "${NOVAOS_TMPDIR:?use a dedicated sibling tmp directory}"
test "$(dirname "$NOVAOS_TMPDIR")" = "$(dirname "$root")/tmp"
test "$(df -k "$NOVAOS_TMPDIR" | awk 'END {print ($4 >= 31457280)}')" = 1
export TMPDIR="$NOVAOS_TMPDIR/" CARGO_TARGET_DIR="$NOVAOS_TMPDIR/target" CARGO_NET_OFFLINE=true PYTHONDONTWRITEBYTECODE=1
src=novaOS/tests/novafs_t5
logs=$NOVAOS_TMPDIR/logs
mkdir -p "$logs"
case ${1:-all} in
  all)
    for step in host build guests performance; do sh "$0" "$step"; done ;;
  host)
    for isa in aarch64 x86_64; do
      triple=$isa-apple-darwin
      export NOVAFS_TARGET="$triple"
      CARGO_TARGET_DIR="$NOVAOS_TMPDIR/outils-hotes" sh novaFS/lab/run build --offline --bin novafs
      sh novaFS/lab/run test --offline --features experimental-transactions --lib --test transactions_t2 --test transactions_t3 --test transactions_t3_pressure --test transactions_t4 --test transactions_t5 --test p9_pannes --test p9_archives --test p7_secure --test p9_migration --test transaction_space --test shortage --test pool_space --test p5_partage --test p5_restitution -- --test-threads=1 --nocapture >"$logs/host-$triple.log" 2>&1
      rustup run stable rustc --edition=2024 --target "$triple" --test "$src/block_wire_test.rs" -o "$NOVAOS_TMPDIR/block-wire-$triple"
      "$NOVAOS_TMPDIR/block-wire-$triple" >"$logs/block-wire-$triple.log"
      sh novaFS/lab/run build --example t5-measure --offline --features experimental-transactions
    done
    sh novaFS/lab/run check --offline --all-features --all-targets
    python3 -B novaOS/tests/abi_registre.py >"$logs/abi.log" 2>&1
    python3 -B novaOS/scripts/controle_api_publiques.py >"$logs/catalog.log" ;;
  build)
    sh "$src/build.sh" nominal
    sh "$src/build.sh" cuts
    sh "$src/build.sh" costs
    python3 -B "$src/meters.py" base
    python3 -B "$src/meters.py" candidate ;;
  guests)
    for arch in aarch64 x86_64; do for sector in 512 4096; do
      python3 -B "$src/tx_guest.py" "$arch" "$sector"
      python3 -B "$src/tx_guest.py" "$arch" "$sector" --costs
      for stage in 1 2 3 4; do python3 -B "$src/cuts.py" "$arch" "$sector" "$stage"; done
    done; done
    python3 -B "$src/saturation.py" --boots 3 ;;
  performance)
    baseline="$NOVAOS_TMPDIR/meter-base"
    if test ! -d "$baseline"; then baseline="$NOVAOS_TMPDIR/meters-target"; fi
    python3 -B "$src/series.py" "$baseline" "$NOVAOS_TMPDIR/meter-candidate" --boots 5
    for arch in aarch64 x86_64; do for sector in 512 4096; do
      python3 -B "$src/tx_guest.py" "$arch" "$sector" --hid-copy
    done; done
    python3 -B "$src/heap.py" ;;
  *) exit 2 ;;
esac
