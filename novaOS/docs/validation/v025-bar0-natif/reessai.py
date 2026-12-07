# SPDX-License-Identifier: MIT
"""Exercer la boucle réellement assemblée avec un firmware simulé.
Exercise the actual patched retry loop against a simulated firmware.
"""
from pathlib import Path
import subprocess
import sys


def main(limine, sortie, arch):
    source = (Path(limine) / "common/lib/misc.c").read_text()
    debut = source.index("const size_t nova_capacite =")
    irq = source.index("#if defined(__x86_64__)", debut)
    suite = source.index("#endif", irq) + len("#endif")
    fin = source.index("// Go through new EFI memmap", suite)
    # Omettre uniquement les instructions privilégiées de masquage IRQ.
    if "GetMemoryMap" in source[irq:suite] or "ExitBootServices" in source[irq:suite]:
        raise ValueError("bloc IRQ")
    corps = source[debut:irq] + source[suite:fin]
    essai = r"""
#include <assert.h>
#include <stdint.h>
#include <string.h>
static int cas, cartes, sorties;
static uint64_t nova_sortie[32];
static int carte(size_t *n, unsigned char *p, size_t *cle, size_t *pas, size_t *v) {
    assert(*n == 160 && !nova_sortie[0]);
    if (++cartes == 2 && cas == 1) return 1;
    *n = cartes == 1 ? 40 : 120;
    *cle = 700 + cartes;
    *pas = 40;
    *v = cas == 3 ? 2 : 1;
    memset(p, cartes, *n);
    return 0;
}
static int quitter(int h, size_t cle) {
    assert(h == 7 && cle == 700u + cartes && !nova_sortie[0]);
    return ++sorties == 1 || cas == 2;
}
static int boucle(void) {
    struct { int (*GetMemoryMap)(size_t *,unsigned char *,size_t *,size_t *,size_t *);
             int (*ExitBootServices)(int,size_t); } services = {carte, quitter}, *gBS = &services;
    unsigned char efi_mmap[160];
    size_t efi_mmap_size=160, efi_mmap_key=0, efi_desc_size=0, efi_desc_ver=0;
    int efi_image_handle=7, status;
    /* CORPS */
    return 1;
fail:
    return 0;
}
int main(void) {
    for (cas=0; cas<4; ++cas) {
        cartes=sorties=0;
        memset(nova_sortie, 0, sizeof nova_sortie);
        int ok=boucle();
        assert(ok == (cas==0 || cas==3));
        assert(cartes==(cas==2 ? 129 : 2) && sorties==cartes-(cas==1));
        if (cas) {
            assert(!nova_sortie[0]);
            continue;
        }
        assert(nova_sortie[0]==UINT64_C(0x3153424541564f4e) &&
               nova_sortie[1]==702 && nova_sortie[2]==40 && nova_sortie[3]==120);
        for (int i=0;i<120;i++) assert(((unsigned char *)(nova_sortie+4))[i]==2);
    }
}
"""
    binaire = str(Path(sortie).resolve())
    subprocess.run(["clang", "-arch", arch, "-std=c11", "-Wno-pointer-bool-conversion",
                    "-x", "c", "-", "-o", binaire], check=True, text=True,
                   input=essai.replace("/* CORPS */", corps))
    subprocess.run([binaire], check=True)
    print("EBS OK: growth, failed refresh, exhausted retries, unknown version")


if __name__ == "__main__":
    main(*sys.argv[1:])
