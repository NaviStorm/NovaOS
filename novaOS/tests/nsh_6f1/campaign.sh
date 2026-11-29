#!/bin/sh
set -eu
cd "$(dirname "$0")/../../.."
trees=$(cd .. && pwd -P)
: "${NOVAOS_TMPDIR:?use an empty private campaign directory under OS-worktrees/tmp}"
case "$(cd "$NOVAOS_TMPDIR" && pwd -P)" in "$trees"/tmp/*) ;; *) exit 2 ;; esac
export TMPDIR="$NOVAOS_TMPDIR/" PYTHONDONTWRITEBYTECODE=1 CARGO_NET_OFFLINE=true
export CARGO_TARGET_DIR="$NOVAOS_TMPDIR/cargo" NOVA_RELAIS_TARGET_DIR="$NOVAOS_TMPDIR/relais"
export RUSTC=$(rustup which --toolchain stable rustc)
reserve() { df -Pk "$NOVAOS_TMPDIR" | awk 'END {exit ($4 < 30*1024*1024)}'; }
reserve
p=novaOS/tests/nsh_6f1
old=novaOS/tests/nsh_6f
case "${1:-}" in
 build)
    NOVAFS_TARGET=aarch64-apple-darwin CARGO_TARGET_DIR="$NOVAOS_TMPDIR/outils-hotes" sh novaFS/lab/run build --offline --bin novafs
    sh "$old/build.sh" 6f1
    ;;
 host)
    sh novaOS/tests/nsh_6e/host.sh > "$NOVAOS_TMPDIR/host-prior.log" 2>&1
    sh "$old/host.sh" examples > "$NOVAOS_TMPDIR/host-examples.log" 2>&1
    python3 -B "$old/test_contract.py" > "$NOVAOS_TMPDIR/host-6f.log" 2>&1
    python3 -B "$p/test_oracle.py" > "$NOVAOS_TMPDIR/host-oracle.log" 2>&1
    python3 -B "$old/verify_public.py" novaOS/docs/validation/nsh-novafs-6f > "$NOVAOS_TMPDIR/host-6f-archive.log" 2>&1
    sh novaOS/tests/nsh_6e/campagne.sh historical > "$NOVAOS_TMPDIR/historical.log" 2>&1
    ;;
 q35)
    for mode in nominal disk-first hid-first; do
        for sector in 512 4096; do
            python3 -B "$p/run.py" "$mode" "$sector"
        done
    done
    for mode in disk-first hid-first; do
        python3 -B "$p/run.py" "$mode" 4096 --in-service
    done
    python3 -B "$old/console_test.py" x86_64
    ;;
 refusals)
    for reason in old-epoch foreign-rid foreign-serial novalogs wrong-profile hid-novalogs masked-hid missing-halt; do
        python3 -B "$p/refusals.py" "$reason"
    done
    ;;
 regressions)
    for arch in aarch64 x86_64; do
        for sector in 512 4096; do python3 -B "$old/native.py" "$arch" nominal "$sector"; done
    done
    python3 -B "$old/witness.py"
    python3 -B "$old/framed.py" x86_64 4096 separate-novalogs
    sh novaOS/tests/nsh_6e/campagne.sh regressions
    ;;
 evidence)
    public="$NOVAOS_TMPDIR/public"
    python3 -B "$p/evidence.py" "$NOVAOS_TMPDIR" "$public"
    python3 -B "$p/verify.py" "$public/qualification-6f1.zip"
    ;;
 *) echo 'build | host | q35 | refusals | regressions | evidence' >&2; exit 2 ;;
esac
reserve
