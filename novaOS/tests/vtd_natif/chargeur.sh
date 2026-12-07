#!/bin/sh
# Chargeur de la VM jetable. Les routines persistantes sont retirées avec le correctif A8.
set -eu
racine=$(cd "$(dirname "$0")/../.." && pwd -P)
build=$(cd "$racine/../../OS-build" && pwd -P)
parent=$(cd "$(dirname "$2")" && pwd -P)
case "$parent" in
    "$build/vtd-backend-production"|"$build/vtd-multidomaines-physiques"|"$build/vtd-remise-materielle"|"$build/vtd-mmio-physique") ;;
    *) exit 2 ;;
esac
[ "$(basename "$2")" = limine ] || exit 2
source="$parent/limine"
printf '%s  %s\n' 84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d "$1" | shasum -a 256 -c -
mkdir "$source"
tar -xf "$1" -C "$source" --strip-components=1
cd "$source"
# Les changements qui introduisent le diagnostic USB privé sont propres au Live.
sed -n '/^--- a\/common\/entry.s3.c/,$p' "$racine/boot/preparation-a8/limine.patch" | patch -p1
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
rustc=$(rustup which --toolchain stable rustc)
host=$("$rustc" -vV | sed -n 's/^host: //p')
export LD_FOR_TARGET=$("$rustc" --print sysroot)/lib/rustlib/$host/bin/gcc-ld/ld.lld
./configure --enable-uefi-x86-64
make -j4
