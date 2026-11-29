#!/bin/sh
# Replays only 6F cells on ordinary files, using the existing exclusive lock inside each runner.
set -eu
cd "$(dirname "$0")/../../.."
: "${NOVAOS_TMPDIR:?private scratch required}"
case "$(cd "$NOVAOS_TMPDIR" && pwd -P)" in "$(cd .. && pwd -P)"/tmp/*) ;; *) exit 2;; esac
export PYTHONDONTWRITEBYTECODE=1 CARGO_NET_OFFLINE=true TMPDIR="$NOVAOS_TMPDIR/"
export CARGO_TARGET_DIR="$NOVAOS_TMPDIR/cargo" NOVA_RELAIS_TARGET_DIR="$NOVAOS_TMPDIR/relais"
export RUSTC="$(rustup which --toolchain stable rustc)"
cell() {
    name=$1
    shift
    df -Pk "$NOVAOS_TMPDIR" | awk 'END {exit ($4 < 30*1024*1024)}'
    # The shared lock also refuses measurements while an unrelated emulator runs.
    if [ "${suite:-}" != functional ]; then
        while ps -axo comm= | grep -Eq '(^|/)qemu-system-|(^|/)hyperfine$'; do sleep 5; done
    fi
    if "$@" >"$NOVAOS_TMPDIR/$name.log" 2>&1; then
        echo "$name OK"
    else
        echo "$name FAILED" >&2
        return 1
    fi
}
p=novaOS/tests/nsh_6f
run_campaign() {
suite=${1:-}
if [ -n "${NOVA6F_EXTERNAL_VM_ROOT:-}" ] && [ "$suite" != functional ]; then
    echo "Le mode de coexistence est réservé à la suite functional." >&2
    exit 2
fi
case "$suite" in
 functional)
    for sector in 512 4096; do
        cell "native-arm-$sector" python3 -B "$p/native.py" aarch64 nominal "$sector"
        cell "q35-refus-$sector" python3 -B "$p/native.py" x86_64 nominal "$sector"
        for arch in aarch64 x86_64; do
            cell "trames-$arch-$sector" python3 -B "$p/framed.py" "$arch" "$sector"
        done
    done
    for arch in aarch64 x86_64; do
        for test in foreign-serial foreign-rid geometry; do
            cell "refus-trames-$arch-$test" python3 -B "$p/framed.py" "$arch" 4096 "$test"
        done
        for test in foreign-rid old-epoch novalogs foreign-serial; do
            cell "refus-natif-$arch-$test" python3 -B "$p/native.py" "$arch" "$test" 4096
        done
    done
    for test in full withdraw isolation-lost power-cut shared-irq separate-novalogs; do
        cell "arm-$test" python3 -B "$p/native.py" aarch64 "$test" 4096
    done
    for arch in aarch64 x86_64; do
        cell "manuels-$arch" python3 -B "$p/framed.py" "$arch" 4096 manuals
    done
    cell q35-novalogs python3 -B "$p/framed.py" x86_64 4096 separate-novalogs
    for rep in 2 3; do
        cell "saturation-$rep" python3 -B "$p/native.py" aarch64 full 4096 --repeat-id "$rep"
    done
    cell file-longue python3 -B "$p/native.py" aarch64 long-command 512
    cell console-operateur python3 -B "$p/console_test.py"
    cell pannes-p9 python3 -B "$p/faults.py"
    cell non-regressions python3 -B "$p/witness.py"
    ;;
 nominal)
    for sector in 512 4096; do
        cell "native-final-$sector" python3 -B "$p/native.py" aarch64 nominal "$sector"
    done
    cell native-large python3 -B "$p/native.py" aarch64 large 4096
    ;;
 controls)
    for arch in aarch64 x86_64; do
        for test in foreign-rid old-epoch novalogs foreign-serial; do
            cell "control-$arch-$test" python3 -B "$p/native.py" "$arch" "$test" 4096
        done
    done
    for arch in aarch64 x86_64; do
        for test in foreign-serial foreign-rid geometry; do
            cell "framed-$arch-$test" python3 -B "$p/framed.py" "$arch" 4096 "$test"
        done
    done
    for test in withdraw isolation-lost; do
        cell "control-aarch64-$test" python3 -B "$p/native.py" aarch64 "$test" 4096
    done
    for sector in 512 4096; do
        cell "blocked-q35-$sector" python3 -B "$p/native.py" x86_64 nominal "$sector"
    done
    ;;
 framed)
    for arch in x86_64 aarch64; do
        for sector in 512 4096; do
            cell "framed-final-$arch-$sector" python3 -B "$p/framed.py" "$arch" "$sector"
        done
    done
    ;;
 measures)
    cell framed-x86_64-large python3 -B "$p/framed.py" x86_64 4096 large
    cell df-arm python3 -B "$p/native.py" aarch64 stat-latency 4096
    cell df-q35 python3 -B "$p/framed.py" x86_64 4096 stat-latency
    ;;
 failures)
    for case_name in full power-cut; do
        cell "native-$case_name" python3 -B "$p/native.py" aarch64 "$case_name" 4096
    done
    ;;
 faults) cell p9-pannes python3 -B "$p/faults.py";;
 regressions)
    for arch in aarch64 x86_64; do
        cell "reg-6e-$arch" python3 -B novaOS/tests/nsh_6e/session.py "$arch" us witness --result "$NOVAOS_TMPDIR/reg-6e-$arch.json"
    done
    cell reg-all sh novaOS/tests/nsh_6e/campagne.sh regressions
    ;;
 *) echo "functional | nominal | controls | framed | measures | failures | faults | regressions" >&2; exit 2;;
esac
}
run_campaign "$@"; exit $?
