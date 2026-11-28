#!/bin/sh
set -eu
: "${NOVAOS_TMPDIR:?répertoire temporaire NovaOS requis}"
export TMPDIR="$NOVAOS_TMPDIR/" PYTHONDONTWRITEBYTECODE=1 CARGO_NET_OFFLINE=true
export RUSTC="$(rustup which --toolchain stable rustc)"
# Appeler depuis la racine du worktree. La copie des composants est privée à chaque construction.
d="$PWD/novaOS/boot/live-5z"
b=${1:?répertoire de sortie}
archive=${2:?archive source limine-10.8.5.tar.xz}
mkdir -p "$b"
b=$(cd "$b" && pwd)
archive=$(cd "$(dirname "$archive")" && pwd)/$(basename "$archive")
sh "$d/chargeur.sh" "$archive" "$b/limine" "$d/limine-usb.patch"
outil="$b/limine/bin/limine"
cd novaOS
export CARGO_TARGET_DIR="$b/rust"
export RUSTFLAGS="-C no-redzone=yes -C relocation-model=static --remap-path-prefix=$PWD/..=/nova --remap-path-prefix=$PWD=/nova/novaOS --remap-path-prefix=$HOME/.cargo=/cargo --remap-path-prefix=$HOME/.rustup=/rustup"
case "${3:-5z}" in
    5z) make ARCH=x86_64 kernel; set -- ;;
    6a|6b|6b-pannes|6b1|6b1-pannes|6c|6c-qemu|6c-qemu-pannes|6c-pannes)
        case "$3" in 6a) profil=live-video-6a ;; 6b) profil=live-smp-6b ;; 6b-pannes) profil=live-smp-6b-pannes ;; 6b1) profil=live-apic-6b1 ;; 6b1-pannes) profil=live-apic-6b1-pannes ;; 6c) profil=live-logs-6c ;; 6c-qemu) profil=live-logs-6c-qemu ;; 6c-qemu-pannes) profil=live-logs-6c-qemu,live-logs-6c-pannes ;; 6c-pannes) profil=live-logs-6c-pannes ;; esac
        capacite=${4:?capacité exacte en octets du fichier disque}
        case "$profil" in live-logs-6c-qemu*)
            RUSTFLAGS="$RUSTFLAGS --cfg curve25519_dalek_backend=\"serial\""
            export RUSTFLAGS ;;
        esac
        make abi-check
        rustup run stable cargo build --release --locked --target x86_64-unknown-none --features "$profil"
        case "$profil" in live-logs-6c-qemu*) cp "$CARGO_TARGET_DIR/x86_64-unknown-none/release/novaos" "$b/noyau-symbolise.elf" ;; esac
        set -- --video-6a ;;
    *) exit 2 ;;
esac
python3 -B "$d/image.py" preparer "$b/stage" "$CARGO_TARGET_DIR/x86_64-unknown-none/release/novaos" "$outil" "$b/limine/bin/BOOTX64.EFI" "$@"
export NOVA5Z_PLAN="$b/stage/PLAN.BIN"
export RUSTFLAGS="--remap-path-prefix=$PWD=/nova/novaOS --remap-path-prefix=$HOME/.cargo=/cargo --remap-path-prefix=$HOME/.rustup=/rustup -C link-arg=/timestamp:0 -C link-arg=/debug:none"
rustup run stable cargo build --offline --locked --manifest-path "$d/Cargo.toml" --target x86_64-unknown-uefi --release
cp "$CARGO_TARGET_DIR/x86_64-unknown-uefi/release/live.efi" "$b/stage/BOOTX64.EFI"
if test "$#" -gt 0; then set -- --octets "$capacite"; fi
python3 -B "$d/image.py" assembler "$b/stage" "$b/novaos-live.img" "$@"
