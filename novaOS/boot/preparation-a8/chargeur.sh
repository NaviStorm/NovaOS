#!/bin/sh
# Usage: chargeur.sh archive source-neuve. Sorties dans l'espace privé de construction.
set -eu
d=$(cd "$(dirname "$0")" && pwd)
src=$2
printf '%s  %s\n' 84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d "$1" | shasum -a 256 -c -
mkdir "$src"
tar -xf "$1" -C "$src" --strip-components=1
cd "$src"
patch -p1 < "$d/../live-5z/limine-usb.patch"
cp "$d/inventaire.h" common/protos/nova_a8.h
cp "$d/observations_pcie.h" common/protos/nova_observations_pcie.h
cp "$d/normalisation_pci.h" common/protos/nova_normalisation_pci.h
cp "$d/ressources_mmio.h" common/protos/nova_ressources_mmio.h
cp "$d/collecte_pci.h" common/protos/nova_collecte_pci.h
case "${3:-}" in
    "") ;;
    --novalogs-usb)
        { echo '#define NOVA_OBSERVER_XHCI 1'; cat "$d/ressources_mmio.h"; } > common/protos/nova_ressources_mmio.h
        cp "$d/../novalogs/usb/racine.h" common/protos/nova_gcd_usb.h
        cp "$d/../novalogs/usb/origine.h" common/drivers/nova_origine_usb.h
        cp "$d/../novalogs/usb/observation.h" common/drivers/nova_observation_usb.h ;;
    --temoin-collecte)
        cp "$d/../collecte-pci/cas-limites.h" common/protos/nova_tests_collecte.h
        { echo '#define NOVA_COLLECTE_FIXTURES 1'; cat "$d/collecte_pci.h"; } > common/protos/nova_collecte_pci.h ;;
    *) exit 2 ;;
esac
patch -p1 < "$d/limine.patch"
patch -p1 < "$d/console-gop.patch"
if [ "${3:-}" = --novalogs-usb ]; then
    patch -p1 < "$d/../novalogs/usb/limine.patch"
fi
test "$#" -le 4
case "${4:-}" in
    --test-carte-ancienne|--test-carte-corrigee)
        # Contre-épreuve réservée aux deux PE jetables du banc Q35.
        python3 -B "$d/placement_hhdm.py" common/protos/limine.c
        if [ "$4" = --test-carte-corrigee ]; then patch -p1 < "$d/carte-hhdm.patch"; fi ;;
    "") patch -p1 < "$d/carte-hhdm.patch" ;;
    *) exit 2 ;;
esac
cp "$d/protection_sortie.h" common/protos/nova_protection_sortie.h
patch -p1 < "$d/sortie_boot.patch"
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
rustc=$(rustup which --toolchain stable rustc)
host=$("$rustc" -vV | sed -n 's/^host: //p')
export LD_FOR_TARGET=$("$rustc" --print sysroot)/lib/rustlib/$host/bin/gcc-ld/ld.lld
./configure --enable-uefi-x86-64
make -j4
