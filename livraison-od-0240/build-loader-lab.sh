#!/bin/sh
# Chargeur jetable : correctifs déjà suivis, aucune modification du démarrage physique.
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$ROOT/livraison-od-0240/paths.sh"
export PATH="/opt/homebrew/opt/llvm/bin:/opt/homebrew/opt/gnu-sed/libexec/gnubin:$PATH"
rustc=$(rustup which --toolchain stable rustc)
host=$("$rustc" -vV | sed -n "s/^host: //p")
export LD_FOR_TARGET=$("$rustc" --print sysroot)/lib/rustlib/$host/bin/gcc-ld/ld.lld
python3 "$ROOT/livraison-od-0240/exclusive.py" 'Chargeur QEMU sans écritures NVRAM' python3 "$ROOT/livraison-od-0240/loader-lab.py"
