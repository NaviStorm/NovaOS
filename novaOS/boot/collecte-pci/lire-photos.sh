#!/bin/sh
# SPDX-License-Identifier: MIT
# Un seul appel. Les photos et le résultat restent locaux.
set -eu
umask 077
test "$#" -ge 2 || { echo 'lire-photos.sh rapport.json photo…' >&2; exit 2; }
ici=$(cd "$(dirname "$0")" && pwd -P)
build=$(cd "$ici/../../../../OS-build" && pwd -P)
test "$(df -k "$build" | tail -1 | awk '{print $4}')" -gt 32505856
tmp=$(mktemp -d "$build/lecture-photo.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
xcrun swiftc -O -module-cache-path "$tmp/modules" "$ici/lire-qr.swift" -o "$tmp/lire-qr"
sortie=$1
shift
python3 -B "$ici/photos.py" --lecteur "$tmp/lire-qr" --sortie "$sortie" -- "$@"
