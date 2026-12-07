#!/bin/sh
# 6E uses only regular lab images and the shared exclusive QEMU lock in each runner.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
cd "$root"
: "${NOVAOS_TMPDIR:?set the private campaign directory}"
wt=$(cd .. && pwd -P)
case "$(cd "$NOVAOS_TMPDIR" && pwd -P)" in "$wt"/tmp/*) ;; *) exit 2;; esac
export TMPDIR="$NOVAOS_TMPDIR/" PYTHONDONTWRITEBYTECODE=1 CARGO_NET_OFFLINE=true
export CARGO_TARGET_DIR="$NOVAOS_TMPDIR/cargo"
export NOVA_BASE5J="${NOVA_BASE5J:-$wt/diagnostic-uefi-phase5j/novaOS/build}"
reserve() { df -Pk "$TMPDIR" | awk 'END {exit ($4 < 30*1024*1024)}'; }
reserve
t=novaOS/tests/nsh_6e
d=novaOS/tests/input_6d
case "${1:-}" in
    build|host|legacy) sh "$t/$1.sh" ;;
    session)
        for arch in x86_64 aarch64; do
            for layout in fr us; do
                reserve
                python3 -B "$t/session.py" "$arch" "$layout" functional --result "$NOVAOS_TMPDIR/functional-$arch-$layout.json"
            done
            for scenario in exit-code revoke disconnect owner-lost history-quota; do
                python3 -B "$t/session.py" "$arch" us "$scenario" --result "$NOVAOS_TMPDIR/$scenario-$arch.json"
            done
        done
        ;;
    fixtures) python3 -B "$t/fixtures.py" ;;
    operator) python3 -B "$t/operator_test.py" ;;
    measures)
        for boot in 1 2 3; do
            for arch in x86_64 aarch64; do
                reserve
                set --
                if [ "$boot" = 1 ]; then set -- --dma-record "$NOVAOS_TMPDIR/trace-$arch.json.gz"; fi
                python3 -B "$t/session.py" "$arch" us pixels --result "$NOVAOS_TMPDIR/pixels-$arch-$boot.json" "$@"
                python3 -B "$t/session.py" "$arch" us endurance --result "$NOVAOS_TMPDIR/endurance-$arch-$boot.json"
            done
        done
        ;;
    regressions)
        sh "$d/campagne.sh" regression
        python3 -B "$d/live.py" "$wt" "$NOVAOS_TMPDIR" "$NOVA_BASE5J" "$CARGO_TARGET_DIR/x86_64-unknown-none/release/novaos" \
            "$NOVAOS_TMPDIR/reg-6d-x86_64.json" --case nominal --case novalogs --case isolation-lost --samples 8
        python3 -B "$d/arm_live.py" "$wt" "$NOVAOS_TMPDIR" "$NOVAOS_TMPDIR/reg-6d-aarch64.json" \
            --elf "$CARGO_TARGET_DIR/aarch64-unknown-none-softfloat/release/novaos" --case fr --case novalogs --case isolation-lost --samples 8
        ;;
    historical)
        validation=novaOS/docs/validation
        for folder in clavier-6d live-noyau-6c live-noyau-6b1; do (cd "$validation/$folder" && shasum -a 256 -c SHA256SUMS); done
        python3 -B "$d/proof.py" "$validation/clavier-6d"
        python3 -B novaOS/boot/live-6b/preuves_6b1.py "$validation/live-noyau-6b1/observations.tar.gz"
        for archive in "$validation/clavier-6d/temoin-novalogs.zip" "$validation/live-noyau-6c/qualification-native.zip"; do
            python3 -B novaOS/boot/live-6c/contrelecture_6c.py verifier "$archive"
        done
        # Darwin sockaddr_un accepts 103 path bytes. Keep the 6C socket in the shared scratch tree.
        short=$(mktemp -d "$wt/tmp/XXXXXX")
        trap 'rmdir "$short"' EXIT
        TMPDIR="$short" python3 -B novaOS/boot/live-6c/test_limites_6c.py
        ;;
    *) echo 'build | host | session | fixtures | operator | measures | legacy | regressions | historical' >&2; exit 2 ;;
esac
reserve
