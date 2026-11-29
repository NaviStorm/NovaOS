#!/bin/sh
# From the dedicated worktree. Compiler outputs stay in a private campaign directory.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
cd "$root"
tool=novaOS/tests/input_6d
: "${NOVAOS_TMPDIR:?Provide an existing private campaign directory under OS-worktrees/tmp}"
[ -d "$NOVAOS_TMPDIR" ]
export TMPDIR="$NOVAOS_TMPDIR/" PYTHONDONTWRITEBYTECODE=1 CARGO_NET_OFFLINE=true
export CARGO_TARGET_DIR="$NOVAOS_TMPDIR/cargo" NOVA_RELAIS_TARGET_DIR="$NOVAOS_TMPDIR/relais"
export RUSTC="$(rustup which --toolchain stable rustc)"
worktrees=${NOVA_WORKTREES:-$(dirname "$root")}
reserve() { df -Pk "$NOVAOS_TMPDIR" | awk 'END {exit ($4 < 30*1024*1024)}' || { echo 'Réserve de 30 Gio insuffisante.' >&2; exit 1; }; }
reserve
build() {
    arch=$1
    case "$arch" in
        x86_64) target=x86_64-unknown-none; feature=input-6d-xhci; routes="hid-fr hid-us ps2-fr ps2-us" ;;
        aarch64) target=aarch64-unknown-none-softfloat; feature=input-6d-xhci; routes="hid-fr hid-us usb-fr usb-us" ;;
        *) exit 2 ;;
    esac
    (cd novaOS && rustup run stable cargo build --offline --locked --release --target "$target" --features "$feature")
    for route in $routes; do
        NOVA_ARCH="$arch" NOVA_KERNEL_ELF="$CARGO_TARGET_DIR/$target/release/novaos" sh novaOS/scripts/iso.sh "input-$route" "$NOVAOS_TMPDIR/$arch-input-$route.iso"
    done
}
case "${1:-}" in
    build) build x86_64; reserve; build aarch64 ;;
    host)
        for arch in aarch64 x86_64; do
            mac="$arch"; [ "$arch" != aarch64 ] || mac=arm64
            rustup run stable rustc --edition 2024 -O --test --target "$arch-apple-darwin" "$tool/host.rs" -o "$NOVAOS_TMPDIR/host-$arch"
            /usr/bin/arch "-$mac" "$NOVAOS_TMPDIR/host-$arch" --test-threads=1 --nocapture
            for entry in events compose; do
                rustup run stable rustc --edition 2024 -A dead_code --target "$arch-apple-darwin" "novaOS/docs/api-publiques/fiches/input/$entry/exemple.rs" -o "$NOVAOS_TMPDIR/exemple-$entry-$arch"
                /usr/bin/arch "-$mac" "$NOVAOS_TMPDIR/exemple-$entry-$arch"
            done
        done
        python3 -B novaOS/scripts/controle_api_publiques.py
        (cd novaOS && python3 -B scripts/generate_abi.py --check && python3 -B tests/abi_registre.py)
        ;;
    guests) python3 -B "$tool/guest.py" "$worktrees" "$NOVAOS_TMPDIR" "$NOVAOS_TMPDIR/guests.json" ;;
    controllers) python3 -B "$tool/usb_lab.py" "$worktrees" "$NOVAOS_TMPDIR" "$NOVAOS_TMPDIR/controllers.json" ;;
    arm) python3 -B "$tool/arm_live.py" "$worktrees" "$NOVAOS_TMPDIR" "$NOVAOS_TMPDIR/arm-smmu.json" --elf "$CARGO_TARGET_DIR/aarch64-unknown-none-softfloat/release/novaos" ;;
    native|interactive|wrap)
        : "${NOVA_BASE5J:?Set NOVA_BASE5J to the qualified 5J build directory}"
        mode=$1; shift
        case "$mode" in
            interactive) set -- --case interactive --layout "${1:-fr}" ;;
            wrap) set -- --case nominal --samples 260 ;;
        esac
        python3 -B "$tool/live.py" "$worktrees" "$NOVAOS_TMPDIR" "$NOVA_BASE5J" "$CARGO_TARGET_DIR/x86_64-unknown-none/release/novaos" "$NOVAOS_TMPDIR/$mode.json" "$@"
        ;;
    window|window-test)
        if [ "$1" = window-test ]; then witness=--witness; else witness=; fi
        python3 -B "$tool/arm_live.py" "$worktrees" "$NOVAOS_TMPDIR" "$NOVAOS_TMPDIR/$1.json" --elf "$CARGO_TARGET_DIR/aarch64-unknown-none-softfloat/release/novaos" --window "${2:-fr}" $witness
        ;;
    graphical)
        python3 -B "$tool/graphical.py" "$worktrees" "$NOVAOS_TMPDIR" "${2:-fr}"
        ;;
    regression)
        for profile in 6b1 6c; do
            feature=live-apic-6b1
            [ "$profile" != 6c ] || feature=live-logs-6c-qemu
            (cd novaOS && RUSTFLAGS='-C no-redzone=yes -C relocation-model=static --cfg curve25519_dalek_backend="serial"' rustup run stable cargo build --release --offline --locked --target-dir "$NOVAOS_TMPDIR/reg" --target x86_64-unknown-none --features "$feature")
            NOVA_ARCH=x86_64 NOVA_KERNEL_ELF="$NOVAOS_TMPDIR/reg/x86_64-unknown-none/release/novaos" sh novaOS/scripts/iso.sh smp-test "$NOVAOS_TMPDIR/$profile-reg.iso"
        done
        python3 -B "$tool/regression.py" "$worktrees" "$NOVAOS_TMPDIR" "$NOVAOS_TMPDIR/regressions.json"
        ;;
    *) echo 'build | host | guests | controllers | arm | native | wrap | interactive [fr|us] | window [fr|us] | window-test | graphical [fr|us] | regression' >&2; exit 2 ;;
esac
reserve
