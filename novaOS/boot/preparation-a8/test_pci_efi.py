"""Exerce le lecteur réel de capacités avec une configuration PCI synthétique."""

import argparse
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
MOCK = r"""
#include <assert.h>
#include <stdint.h>
#include <string.h>
typedef uint8_t UINT8;
typedef uint16_t UINT16;
typedef uint32_t UINT32;
enum { EfiPciIoWidthUint8=1, EfiPciIoWidthUint16=2, EfiPciIoWidthUint32=4 };
struct nova_a8_pci { uint8_t primaire, secondaire, dernier; };
typedef struct pci EFI_PCI_IO_PROTOCOL;
struct pci {
    struct { int (*Read)(struct pci *, unsigned, unsigned, unsigned, void *); } Pci;
    unsigned char config[256];
    unsigned lectures, refus;
};
static int lire(struct pci *p, unsigned largeur, unsigned pos, unsigned n, void *out) {
    assert(n == 1 && (largeur == 1 || largeur == 2 || largeur == 4));
    assert(pos <= 256 - largeur && pos % largeur == 0 && ++p->lectures <= 100);
    if (p->refus == pos) return 1;
    memcpy(out, &p->config[pos], largeur);
    return 0;
}
"""
SCENARIOS = r"""
int main(void) {
    struct pci p = { .Pci.Read=lire };
    p.config[4] = 4;
    p.config[6] = 16;
    p.config[0x10] = 4;
    p.config[0x34] = 0x40;
    p.config[0x40] = 5;
    p.config[0x41] = 0x60;
    p.config[0x42] = 0x81;
    p.config[0x60] = 17;
    p.config[0x63] = 0x80;
    struct nova_a8_pci nic = {0};
    nova_eth_config(&p, &nic);
    assert(nic.primaire == 0x84 && nic.secondaire == 0x84 && nic.dernier == 0x8f);
    const struct { unsigned off, val; } erreurs[] = {
        {0x34,0}, {0x34,0x3c}, {0x34,0x41}, {0x41,0x40}, {0x41,0x44},
        {0x41,0xfc}, {0x60,5}, {0x61,0x40}, {0x60,0xff}, {0x42,0x7f}
    };
    for (unsigned i=0; i<sizeof erreurs/sizeof erreurs[0]; i++) {
        struct pci q=p;
        q.lectures=0;
        q.config[erreurs[i].off]=erreurs[i].val;
        if (erreurs[i].val == 0xfc) q.config[0xfc]=17;
        struct nova_a8_pci f={0};
        nova_eth_config(&q, &f);
        assert(f.dernier==0);
    }
    for (unsigned i=0; i<2; i++) {
        p.refus=i ? 0x62 : 0x34;
        struct nova_a8_pci f={0};
        nova_eth_config(&p,&f);
        assert(f.dernier==0);
    }
    p.refus=0;
    p.config[6]=0;
    struct nova_a8_pci sans={0};
    nova_eth_config(&p,&sans);
    assert(sans.dernier==0x80);
    return 0;
}
"""


def tester(sortie):
    source = (HERE / "inventaire.h").read_text()
    debut = source.index("static void nova_eth_config(")
    fin = source.index("\n}", debut) + 2
    with tempfile.TemporaryDirectory(dir=sortie) as temp:
        for arch in ("arm64", "x86_64"):
            exe = Path(temp) / arch
            subprocess.run(
                [
                    "clang",
                    "-arch",
                    arch,
                    "-std=c11",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    "-x",
                    "c",
                    "-",
                    "-o",
                    exe,
                ],
                input=MOCK + source[debut:fin] + SCENARIOS,
                text=True,
                check=True,
            )
            subprocess.run(["/usr/bin/arch", "-" + arch, exe], check=True)
            print(
                arch,
                "PCI MSI/MSI-X : nominal, absence, erreurs de lecture et listes invalides OK",
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sortie", type=Path)
    tester(parser.parse_args().sortie)
