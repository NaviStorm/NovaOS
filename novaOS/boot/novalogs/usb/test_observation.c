// SPDX-License-Identifier: MIT
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

typedef struct pci EFI_PCI_IO_PROTOCOL;
enum { EfiPciIoWidthUint32 = 2 };
struct pci {
    struct { int (*Read)(struct pci *, unsigned, unsigned, unsigned, void *); } Pci;
    struct { int (*Read)(struct pci *, unsigned, unsigned, uint64_t, unsigned, void *); } Mem;
    unsigned config_lues, mem_lues;
    uint32_t commande, registres[256];
    bool instable;
};
struct nova_origine_usb { uint32_t etat[8]; uint64_t pci_bar, cpu_bar, taille_bar, gcd; };
static void *nova_usb_pont;
#include "observation.h"

static int config(struct pci *p, unsigned w, unsigned off, unsigned n, void *v) {
    assert(w == EfiPciIoWidthUint32 && off == 4 && n == 1);
    *(uint32_t *)v = p->commande;
    if (++p->config_lues == 1 && p->instable) p->commande ^= 2;
    return 0;
}
static int mmio(struct pci *p, unsigned w, unsigned bar, uint64_t off, unsigned n, void *v) {
    assert(w == EfiPciIoWidthUint32 && bar == 0 && n == 1 && off % 4 == 0);
    assert(off+4 <= nova_usb_taille_bar && off < sizeof(p->registres));
    p->mem_lues++;
    *(uint32_t *)v = p->registres[off/4];
    return 0;
}
int main(void) {
    for (unsigned cas = 0; cas < 10; cas++) {
        struct pci p = {.Pci={config},.Mem={mmio},.commande=6}, autre = {0};
        struct nova_origine_usb o = {0};
        nova_usb_obs=&o; nova_usb_io=&p; nova_usb_taille_bar=0;
        nova_usb_bar_validee(cas==1 ? &autre : &p, 0x1000, 0x1000, sizeof(p.registres), &p);
        p.registres[0]=0x01100040; p.registres[1]=0x04000010;
        p.registres[4]=0x00200000;
        p.registres[16]=1; p.registres[17]=0;
        p.registres[32]=0x01000302; // Protocole puis Legacy Support.
        p.registres[35]=0x10001; p.registres[36]=1;
        switch (cas) {
            case 2: p.commande=0; break;
            case 3: p.registres[4]=0xffff0000; break;
            case 4: p.registres[35]=0x00010101; break;
            case 5: p.registres[35]=0x00010201; p.registres[37]=1; break;
            case 6: p.instable=true; break;
            case 7: p.registres[4]=0; break;
            case 8: p.registres[32]=UINT32_MAX; break;
        }
        nova_usb_etat(cas!=0);
        if (cas < 3) assert(p.mem_lues == 0);
        assert(o.etat[0] == (cas==7 || cas==9));
        if (cas==9) assert(o.etat[3]==1 && o.etat[4]==0 && o.etat[5]==0x10001 && o.etat[6]==1 && o.etat[7]==2);
        if (cas==7) assert(o.etat[5]==0 && o.etat[7]==0);
    }
    struct nova_origine_usb g = {.cpu_bar=8192};
    nova_usb_obs=&g; nova_usb_taille_bar=4096; nova_usb_controleur=&g;
    nova_usb_gcd(0,4096,1,1,3,&g,&g); assert(g.gcd==0);
    nova_usb_gcd(8192,4096,1,1,3,&g,&g); assert(g.gcd==127);
    nova_usb_gcd(8192,4096,1,1,3,NULL,&g); assert(g.gcd==255);
    g.gcd=0; nova_usb_gcd(8192,8192,1,1,3,&g,NULL); assert(g.gcd==29);
    g.gcd=0; nova_usb_gcd(8192,4096,1,0x8000000000000000ull,3,&g,&g); assert(g.gcd==119);
    return 0;
}
