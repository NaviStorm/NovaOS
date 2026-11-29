#!/bin/sh
# Bind the mounted media and the user executable to a successful real command in each layout.
set -eu
for arch in x86_64 aarch64; do
    for layout in fr us; do
        python3 -B novaOS/tests/nsh_6e/session.py "$arch" "$layout" witness --result "$NOVAOS_TMPDIR/witness-$arch-$layout.json"
    done
done
