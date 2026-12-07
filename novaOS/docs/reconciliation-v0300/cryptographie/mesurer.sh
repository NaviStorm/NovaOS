#!/bin/sh
# SPDX-License-Identifier: MIT
# Darwin. Exécuter depuis OS, vers une cible neuve sous OS-build.
# Run from OS into a fresh directory under OS-build.
set -eu
umask 077
test "$#" -eq 1
racine=$(cd ../OS-build && pwd -P)
parent=$(cd "$(dirname "$1")" && pwd -P)
case "$parent/" in "$racine/"*) ;; *) exit 2 ;; esac
test "$(df -k "$racine" | tail -1 | awk '{print $4}')" -gt 33554432
mkdir "$1"
export CARGO_TARGET_DIR=$(cd "$1" && pwd -P)
export RUSTC=$(rustup which --toolchain stable rustc)
"$RUSTC" -V
source_lock="$PWD/novaOS/boot/diagnostic-5r/Cargo.lock"
cp "$source_lock" "$CARGO_TARGET_DIR/Cargo.lock"
cp "$(dirname "$0")/mesure.rs" "$CARGO_TARGET_DIR/mesure.rs"
cat >"$CARGO_TARGET_DIR/Cargo.toml" <<'TOML'
[workspace]
[package]
name="mesure-ed25519"
edition="2024"
version="0.0.0"
publish=false
[[bin]]
name="mesure-ed25519"
path="mesure.rs"
[dependencies]
ed25519-dalek={version="=2.2.0",default-features=false}
[profile.release]
panic="abort"
overflow-checks=true
codegen-units=1
lto=true
strip=true
TOML
cd "$CARGO_TARGET_DIR"
rustup run stable cargo tree --offline --prefix none >versions.txt
python3.12 - "$source_lock" <<'PYTHON'
import sys
import tomllib
def entries(p):
    with open(p, "rb") as f:
        return {(q["name"], q["version"], q["checksum"])
                for q in tomllib.load(f)["package"] if "checksum" in q}
current = entries("Cargo.lock")
if not current or not current <= entries(sys.argv[1]):
    raise SystemExit("Dépendance étrangère au verrou de référence")
PYTHON
for arch in aarch64 x86_64; do
    cible=$arch-apple-darwin
    rustup run stable cargo build --offline --locked --release --target "$cible" >&2
    exe="$CARGO_TARGET_DIR/$cible/release/mesure-ed25519"
    LC_ALL=C /usr/bin/time -l "$exe" 2>"$exe.temps" || { cat "$exe.temps" >&2; exit 1; }
    grep 'maximum resident set size' "$exe.temps"
done
