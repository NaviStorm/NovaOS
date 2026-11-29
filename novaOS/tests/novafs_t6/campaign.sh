#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(git rev-parse --show-toplevel)
cd "$root"
: "${NOVAOS_TMPDIR:?select the dedicated T6 scratch directory}"
work=$(cd "$NOVAOS_TMPDIR" && pwd -P)
test "$(dirname "$work")" = "$(dirname "$root")/tmp"
test -f "$work/logs/inputs.json"
test "$(df -k "$work" | awk 'END {print ($4 >= 31457280)}')" = 1
export NOVAOS_TMPDIR="$work" TMPDIR="$work/" CARGO_TARGET_DIR="$work/target"
export NOVA_RELAIS_TARGET_DIR="$work/relais" CARGO_NET_OFFLINE=true PYTHONDONTWRITEBYTECODE=1
t=novaOS/tests
case "$1" in
  saturation) python3 -B "$t/novafs_t5/saturation.py" --boots 1 ;;
  transactions|save|reboot)
    for arch in aarch64 x86_64; do
      for sector in 512 4096; do
        case "$1" in
          transactions) python3 -B "$t/novafs_t5/tx_guest.py" "$arch" "$sector" ;;
          save) python3 -B "$t/novafs_t5/save.py" t6 "$arch" "$sector" "$work/frozen/meter-t5/$arch/novaos.elf" ;;
          reboot) python3 -B "$t/novafs_t6/reboot.py" "$arch" "$sector" ;;
        esac
        if test "$1" != transactions; then
          python3 -B "$t/novafs_t6/boot_media.py" "$1" "$arch" "$sector"
        fi
      done
    done ;;
  *) exit 2 ;;
esac
