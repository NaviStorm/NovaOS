#!/bin/sh
# SPDX-License-Identifier: MIT
# Run from the dedicated T4 worktree with the documented Darwin/6F prerequisites.
set -eu
root=$(git rev-parse --show-toplevel)
cd "$root"
: "${NOVAOS_TMPDIR:?set a dedicated T4 scratch directory}"
test "$(dirname "$NOVAOS_TMPDIR")" = "$(dirname "$root")/tmp"
test "$(df -k "$NOVAOS_TMPDIR" | awk 'END {print ($4 >= 31457280)}')" = 1
export CARGO_TARGET_DIR="$NOVAOS_TMPDIR/target" TMPDIR="$NOVAOS_TMPDIR/" PYTHONDONTWRITEBYTECODE=1 CARGO_NET_OFFLINE=true
logs=$NOVAOS_TMPDIR/logs
mkdir -p "$logs"
case ${1:-all} in
    all)
        for part in host build guests costs; do sh "$0" "$part"; done ;;
    host)
        python3 -B novaFS/lab/transactions_t4/baseline.py
        sh novaOS/tests/novafs_t3/host.sh > "$logs/t3-host.log" 2>&1
        for isa in aarch64 x86_64; do
            export NOVAFS_TARGET="$isa-apple-darwin" T4_EVIDENCE="$NOVAOS_TMPDIR/host/$isa"
            mkdir -p "$T4_EVIDENCE"
            CARGO_TARGET_DIR="$NOVAOS_TMPDIR/outils-hotes" sh novaFS/lab/run build --offline --bin novafs > "$logs/reader-$isa.log" 2>&1
            sh novaFS/lab/run test --offline --features experimental-transactions --test transactions_t4 -- --test-threads=1 --nocapture > "$logs/t4-$isa.log" 2>&1
            sh novaFS/lab/run test --offline --features experimental-transactions --test transactions_t2 -- --nocapture > "$logs/t2-$isa.log" 2>&1
            sh novaFS/lab/run test --offline --test p9_pannes --test p7_secure -- --test-threads=1 > "$logs/p9-security-$isa.log" 2>&1
            mach=$isa
            if test "$isa" = aarch64; then mach=arm64; fi
            T4_READER="$NOVAOS_TMPDIR/outils-hotes/$NOVAFS_TARGET/release/novafs" arch "-$mach" /usr/bin/python3 -B novaFS/lab/transactions_t4/test_recover.py > "$logs/admin-$isa.log" 2>&1
        done ;;
    build)
        sh novaOS/tests/novafs_t4/build.sh novafs-t4-exit-f1 novafs-t4-exit-f2 novafs-t4-relay-f1 novafs-t4-relay-f2 novafs-t4-flight novafs-t4-replay novafs-transactions-t3 ;;
    guests)
        for case in prepare-death publication-death; do sh novaOS/tests/novafs_t3/campaign.sh "$case"; done
        for isa in aarch64 x86_64; do for sector in 512 4096; do
            for stage in 1 2; do
                python3 -B novaOS/tests/novafs_t4/reboot.py "$isa" "$sector" "$stage"
                python3 -B novaOS/tests/novafs_t4/reboot.py "$isa" "$sector" "$stage" --relay
                for cause in withdraw loss; do python3 -B novaOS/tests/novafs_t4/flight.py "$isa" "$sector" "$stage" "$cause"; done
            done
            python3 -B novaOS/tests/novafs_t4/replay.py "$isa" "$sector"
        done; done ;;
    costs) python3 -B novaOS/tests/novafs_t4/measure.py > "$logs/exclusive.log" 2>&1 ;;
    *) exit 2 ;;
esac
