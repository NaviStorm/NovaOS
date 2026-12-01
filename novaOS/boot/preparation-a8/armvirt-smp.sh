#!/bin/sh
# Construit le CD de non-régression ArmVirt avec la politique de non-écriture de Limine.
set -eu
d=$(cd "$(dirname "$0")" && pwd)
nova=$(cd "$d/../.." && pwd)
r=$(cd "$1" && pwd -P)
case "$r" in "$(cd "$nova/../../OS-build" && pwd -P)"/*) ;; *) exit 2 ;; esac
archive=$2
py=$3
kernel=$4
printf '%s  %s\n' 84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d "$archive" | shasum -a 256 -c -
mkdir "$r/chargeur-arm" "$r/cd-arm"
tar -xf "$archive" -C "$r/chargeur-arm" --strip-components=1
cd "$r/chargeur-arm"
# Aucun inventaire PCI A8 x86. Seuls les hunks communs après limine.c concernent ce CD.
sed -n '/^--- a\/common\/entry.s3.c/,$p' "$d/limine.patch" | patch -p1
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
rustc=$(rustup which --toolchain stable rustc)
host=$("$rustc" -vV | sed -n 's/^host: //p')
export LD_FOR_TARGET=$("$rustc" --print sysroot)/lib/rustlib/$host/bin/gcc-ld/ld.lld
./configure --enable-uefi-aarch64
make -j4
cd "$r/cd-arm"
mkdir -p EFI/BOOT boot
cp "$r/chargeur-arm/bin/BOOTAA64.EFI" EFI/BOOT/
cp "$kernel" boot/novaos.elf
cp "$nova/boot/limine.conf" .
printf '    cmdline: smp-test\n' >> limine.conf
(cd "$nova/third_party/limine" && shasum -a 256 -c SHA256SUMS)
"$py" -B - <<'PY'
from pathlib import Path
from pyfatfs.PyFat import PyFat
from pyfatfs.PyFatFS import PyFatFS
path = Path("boot/esp.bin")
with path.open("xb") as f:
    f.truncate(8 << 20)
fat = PyFat()
fat.mkfs(str(path),fat_type=PyFat.FAT_TYPE_FAT16,size=8 << 20)
fat.close()
pe = Path("EFI/BOOT/BOOTAA64.EFI").read_bytes()
with PyFatFS("boot/esp.bin") as fs:
    fs.makedirs("/EFI/BOOT")
    fs.writebytes("/EFI/BOOT/BOOTAA64.EFI", pe)
with PyFatFS("boot/esp.bin", read_only=True) as fs:
    assert fs.readbytes("/EFI/BOOT/BOOTAA64.EFI")==pe
PY
xorriso -as mkisofs -R -J -V NOVAOS -e boot/esp.bin -no-emul-boot -efi-boot-part \
    --efi-boot-image --protective-msdos-label -o "$r/arm-smp.iso" .
