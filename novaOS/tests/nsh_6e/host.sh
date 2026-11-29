#!/bin/sh
# The decoder uses the same wire, composer and control keys as the no_std process.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
cd "$root"
: "${NOVAOS_TMPDIR:?private directory under OS-worktrees/tmp}"
export TMPDIR="$NOVAOS_TMPDIR/" PYTHONDONTWRITEBYTECODE=1
sh novaOS/tests/input_6d/campagne.sh host
for host in aarch64 x86_64; do
    mac="$host"; [ "$host" != aarch64 ] || mac=arm64
    for suite in decoder apic courtier; do
        case "$suite" in
            decoder) src=novaOS/tests/nsh_6e/decoder.rs ;;
            apic) src=novaOS/boot/live-6b/tests_calcul.rs ;;
            courtier) src=novaOS/boot/live-6c/test_courtier.rs ;;
        esac
        rustup run stable rustc --edition 2024 -O --test --target "$host-apple-darwin" "$src" -o "$NOVAOS_TMPDIR/$suite-$host"
        /usr/bin/arch "-$mac" "$NOVAOS_TMPDIR/$suite-$host" --test-threads=1
    done
done
for target in aarch64-unknown-none-softfloat x86_64-unknown-none; do
    set -- "$NOVAOS_TMPDIR/cargo/$target/release/build"/novaos-*/out/service-target/"$target"/release/deps/libnova_cli-*.rlib
    [ "$#" -eq 1 ] && [ -f "$1" ] || { echo "ambiguous nova_cli" >&2; exit 1; }
    library=$1
    for entry in focus-open focus-wait terminal-decode terminal-new terminal-buffered terminal-closed; do
        rustup run stable rustc --edition 2024 --crate-name exemple --crate-type lib --target "$target" \
            -C panic=abort -L "dependency=$(dirname "$library")" --extern "nova_cli=$library" \
            "novaOS/docs/api-publiques/fiches/input/$entry/exemple.rs" -o "$NOVAOS_TMPDIR/$entry-$target.rlib"
    done
done
