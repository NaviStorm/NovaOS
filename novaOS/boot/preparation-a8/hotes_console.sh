#!/bin/sh
# Essais hôtes des sources du candidat, sans périphérique physique.
set -eu
p=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
repo=$(CDPATH= cd -- "$p/../../.." && pwd)
b=$(CDPATH= cd -- "$1" && pwd)
src=$(CDPATH= cd -- "$2" && pwd)
[ "$(dirname "$b")" = "$(dirname "$repo")/OS-build" ] || exit 2
export RUSTC="$(rustup which --toolchain stable rustc)"
export RUSTDOC="$(rustup which --toolchain stable rustdoc)"
python3 -B "$p/test_gop.py" "$src" "$b"
for cpu in arm64 x86_64; do
    case "$cpu" in arm64) cible=aarch64-apple-darwin;; x86_64) cible=x86_64-apple-darwin;; esac
    /usr/bin/clang -arch "$cpu" -O2 -Wall -Wextra -Wno-unused-function -fshort-wchar \
        -I"$src/picoefi/inc" -I"$src/common/protos" "$p/test_ressources_efi.c" -o "$b/ressources-$cpu"
    /usr/bin/arch "-$cpu" "$b/ressources-$cpu"
    echo "$cpu ressources EFI, BAR mixtes et refus OK"
    for suite in remise mmio; do
        "$RUSTC" --edition 2024 --target "$cible" --test "$p/${suite}_tests.rs" \
            -o "$b/$suite-$cpu" -Awarnings
        /usr/bin/arch "-$cpu" "$b/$suite-$cpu" > "$b/$suite-$cpu.txt"
    done
    rustup run stable cargo test --locked --offline --release --target "$cible" \
        --manifest-path "$repo/novaOS/tests/console_rapport/Cargo.toml" --target-dir "$b/tests-console" \
        -- --nocapture > "$b/rendu-$cpu.txt" 2>&1
done
