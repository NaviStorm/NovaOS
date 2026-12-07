#!/bin/sh
# Comparaison fonctionnelle et pic de pool EFI sur les mêmes octets synthétiques.
set -eu
p=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
repo=$(CDPATH= cd -- "$p/../../.." && pwd)
b=$(CDPATH= cd -- "$1" && pwd)
[ "$(dirname "$b")" = "$(dirname "$repo")/OS-build" ] || exit 2
src="$b/limine-qualifie"
base=6c0fbaf5793ee3d49555a602ca771949bd02d868
mkdir -p "$b/ancien-entetes"
for f in inventaire observations_pcie ressources_mmio; do
    case "$f" in inventaire) nom=nova_a8;; *) nom=nova_$f;; esac
    git -C "$repo" show "$base:novaOS/boot/preparation-a8/$f.h" > "$b/ancien-entetes/$nom.h"
done
for cpu in arm64 x86_64; do
    for v in ancien nouveau; do
        case "$v" in ancien) set -- -I"$b/ancien-entetes";; nouveau) set -- -DMESURE_NOUVELLE -I"$src/common/protos";; esac
        /usr/bin/clang -arch "$cpu" -O2 -Wall -Wextra -Wno-unused-function -fshort-wchar \
            -I"$src/picoefi/inc" "$@" "$p/comparer_ressources.c" -o "$b/differentiel-$cpu-$v"
        /usr/bin/arch "-$cpu" "$b/differentiel-$cpu-$v" > "$b/differentiel-$cpu-$v.txt"
    done
done
for cpu in arm64 x86_64; do
    case "$cpu" in arm64) cible=aarch64-apple-darwin;; x86_64) cible=x86_64-apple-darwin;; esac
    /usr/bin/arch "-$cpu" "$b/differentiel-$cpu-nouveau" --projection > "$b/projection-$cpu.bin"
    rustup run stable rustc --edition 2024 --target "$cible" -Awarnings \
        "$p/verifier_projection.rs" -o "$b/verifier-projection-$cpu"
    /usr/bin/arch "-$cpu" "$b/verifier-projection-$cpu" "$b/projection-$cpu.bin" > "$b/projection-$cpu.txt"
done
cmp "$b/projection-arm64.bin" "$b/projection-x86_64.bin"
