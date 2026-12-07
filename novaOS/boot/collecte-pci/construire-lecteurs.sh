#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
umask 077
ici=$(cd "$(dirname "$0")" && pwd -P)
racine=$(cd "$ici/../../.." && pwd -P)
p=$(cd "$racine/../OS-build" && pwd -P)
test "$#" -eq 1 || exit 2
parent=$(cd "$(dirname "$1")" && pwd -P)
case "$parent" in "$p"|"$p"/*) ;; *) exit 2 ;; esac
d="$parent/$(basename "$1")"
# Répertoire neuf, sans écrasement de manifeste ni de binaire préexistant.
mkdir "$d"
test "$(df -k "$d" | tail -1 | awk '{print $4}')" -gt 33554432
xcrun swiftc -O -module-cache-path "$d/modules" "$ici/lire-qr.swift" -o "$d/lire-qr"
# Le binaire hôte importe directement le module du noyau.
cat >"$d/Cargo.toml" <<EOF
[package]
name="rendu"
version="0.0.0"
edition="2024"
[[bin]]
name="rendu"
path="$ici/rendu.rs"
[dependencies]
qrcodegen-no-heap="=1.8.1"
sha2={version="0.10",default-features=false}
ruzstd={version="=0.9.1",default-features=false}
EOF
CARGO_TARGET_DIR="$d/cargo" rustup run stable cargo build --offline --release --manifest-path "$d/Cargo.toml"
