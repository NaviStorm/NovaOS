#!/bin/sh
set -eu
cd "$(dirname "$0")/../../.."
: "${NOVAOS_TMPDIR:?private scratch required}"
case "$(cd "$NOVAOS_TMPDIR" && pwd -P)" in "$(cd .. && pwd -P)"/tmp/*) ;; *) exit 2;; esac
export TMPDIR="$NOVAOS_TMPDIR/" CARGO_NET_OFFLINE=true PYTHONDONTWRITEBYTECODE=1
df -Pk "$NOVAOS_TMPDIR" | awk 'END {exit ($4 < 30*1024*1024)}'
case "${1:-}" in
 examples)
    python3 -B novaOS/scripts/controle_api_publiques.py
    for target in aarch64-unknown-none-softfloat x86_64-unknown-none; do
        set -- "$NOVAOS_TMPDIR/cargo/$target/release/build"/novaos-*/out/service-target/"$target"/release/deps/libnova_cli-*.rlib
        [ "$#" -eq 1 ] && [ -f "$1" ] || exit 2
        library=$1
        for example in input/focus-explicit storage/p9-space; do
            name=${example##*/}
            rustup run stable rustc --edition 2024 --crate-name exemple --crate-type lib --target "$target" \
               -C panic=abort -L "dependency=$(dirname "$library")" --extern "nova_cli=$library" \
               "novaOS/docs/api-publiques/fiches/$example/exemple.rs" -o "$NOVAOS_TMPDIR/$name-$target.rlib"
            echo "$target $example OK"
        done
    done
    ;;
 fs)
    for target in aarch64-apple-darwin x86_64-apple-darwin; do
        log="$NOVAOS_TMPDIR/fs-host-$target.log"
        if NOVAFS_TARGET="$target" CARGO_TARGET_DIR="$NOVAOS_TMPDIR/outils-hotes" sh novaFS/lab/run test --offline \
            --test p9_pannes --test clients --test transaction_space --test durability --test crash --test coordinator >"$log" 2>&1; then
            cat "$log"
        else
            cat "$log" >&2
            exit 1
        fi
    done
    ;;
 *) echo 'examples | fs' >&2; exit 2;;
esac
