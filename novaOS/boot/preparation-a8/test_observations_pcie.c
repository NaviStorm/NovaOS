// SPDX-License-Identifier: MIT
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
typedef uint32_t UINT32;
enum { EfiPciIoWidthUint32 = 2 };
struct nova_a8_pci { uint16_t segment; uint8_t bus, devfn; uint32_t ident, classe, config; };
typedef struct pci EFI_PCI_IO_PROTOCOL;
struct pci {
    struct { int (*Read)(struct pci *, unsigned, unsigned, unsigned, void *); } Pci;
    uint32_t mots[1024];
    unsigned lectures, refus, instable, interdit;
};
typedef struct racine EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL;
struct racine {
    struct { int (*Read)(struct racine *, unsigned, uint64_t, unsigned, void *); } Pci;
    struct pci *source;
    uint64_t bdf;
};
#include "observations_pcie.h"
static int lire_racine(struct racine *r, unsigned largeur, uint64_t adresse, unsigned n, void *v) {
    unsigned ext = adresse >> 32;
    assert((uint32_t)adresse == r->bdf && ext >= 256 && ext < 4096 && !(ext & 3));
    assert(n == 1 && largeur == EfiPciIoWidthUint32);
    *(uint32_t *)v = r->source->mots[ext/4];
    return 0;
}
static int lire(struct pci *p, unsigned width, unsigned pos, unsigned n, void *out) {
    assert(width == EfiPciIoWidthUint32 && n == 1 && pos <= 4092 && pos % 4 == 0);
    assert(++p->lectures < 100);
    assert(!p->interdit || pos!=p->interdit);
    if (p->refus == pos) return 1;
    *(uint32_t *)out = p->mots[pos/4];
    if (p->instable == pos) p->mots[pos/4] ^= 4;
    return 0;
}
int main(void) {
    assert(nova_acs_separe(0xa1138086) && !nova_acs_separe(0xa1131234));

    struct nova_a8_pci f={.segment=1,.bus=3,.devfn=8};
    struct pci p={.Pci.Read=lire};
    p.mots[4/4]=0x100004;
    p.mots[0x34/4]=0x40;
    p.mots[0x40/4]=0x420010;
    p.mots[0x100/4]=0x1081000d;
    p.mots[0x104/4]=0x001d001f;
    p.mots[0x108/4]=0x1101000f;
    p.mots[0x10c/4]=0x80000000;
    p.mots[0x110/4]=0x12010013;
    p.mots[0x114/4]=1;
    p.mots[0x120/4]=0x0001001b;
    p.mots[0x124/4]=0;
    struct nova_obs_pcie o;
    nova_notation_pcie((struct nova_cfg){.io=&p},&f,5,&o);
    assert(o.index==5 && o.segment==1 && o.bus==3 && o.devfn==8 && o.etat==2 &&
           o.commande==4 && o.type_port==4 && o.acs==1 && o.acs_cap==31 && o.acs_ctl==29 &&
           o.disponibles==7 && o.actifs==3);
    f.ident=0xa1138086;
    nova_notation_pcie((struct nova_cfg){.io=&p},&f,5,&o);
    assert(o.etat==6 && !o.acs);
    f.ident=0;
    const unsigned erreurs[][2]={{0x100,0x1001000d},{0x108,0x1101000d},{0x100,0xffffffff},
                                  {0x100,0xffe1000d},{0x34,0x42},{0x40,0x424010}};
    for(unsigned i=0;i<sizeof erreurs/sizeof erreurs[0];i++){
        struct pci q=p; q.lectures=0; q.mots[erreurs[i][0]/4]=erreurs[i][1];
        nova_notation_pcie((struct nova_cfg){.io=&q},&f,0,&o); assert(o.etat==(i>=4 ? 0 : i==2 ? 3 : 4) && !o.actifs && !o.acs);
    }
    for(unsigned i=0;i<2;i++){
        struct pci q=p; q.lectures=0;
        if(i) q.refus=0x104; else q.instable=4;
        nova_notation_pcie((struct nova_cfg){.io=&q},&f,0,&o); assert(o.etat==(i ? 3 : 0) && o.commande==(i ? 4 : 0));
    }
    struct pci q=p; q.lectures=0;
    q.mots[0x100/4]=0x1201000d; q.mots[0x120/4]=0x1081001b;
    q.mots[0x110/4]=0x00010013;
    nova_notation_pcie((struct nova_cfg){.io=&q},&f,0,&o); assert(o.etat==2 && o.disponibles==7);
    q.lectures=0; q.instable=0x104;
    nova_notation_pcie((struct nova_cfg){.io=&q},&f,0,&o); assert(o.etat==5 && o.commande==4 && !o.acs);
    q=p; q.lectures=0; q.mots[0x100/4]=0;
    nova_notation_pcie((struct nova_cfg){.io=&q},&f,0,&o); assert(o.etat==2 && !o.disponibles && !o.acs);
    // Tête nulle chaînée et terminaison nulle hors de l'offset initial.
    q=p; q.lectures=0; q.mots[0x100/4]=0x180f0000; q.mots[0x180/4]=0x1901000d;
    q.mots[0x184/4]=0x001d001f; q.mots[0x190/4]=0;
    nova_notation_pcie((struct nova_cfg){.io=&q},&f,0,&o);
    assert(o.etat==2 && o.acs_ctl==29);
    q.lectures=0; q.mots[0x180/4]=0x10000000;
    nova_notation_pcie((struct nova_cfg){.io=&q},&f,0,&o); assert(o.etat==4);
    q=p; q.lectures=0; q.mots[0x100/4]=0x0002000d;
    nova_notation_pcie((struct nova_cfg){.io=&q},&f,0,&o); assert(o.etat==6 && !o.acs);
    struct racine root = {.Pci.Read=lire_racine,.bdf=0x03110000,.source=&p};
    q=p; q.lectures=0; q.refus=0x100;
    struct nova_cfg double_vue = {.io=&q,.racine=&root,.adresse=root.bdf};
    nova_notation_pcie(double_vue,&f,0,&o); assert(o.etat==2 && o.acs_ctl==29);
    q.lectures=0; q.mots[0x104/4]^=1;
    nova_notation_pcie(double_vue,&f,0,&o); assert(o.etat==3 && !o.acs);
    // Aucune poursuite de l'annexe EFI dans des journaux ou corps opaques,
    // même si un lien falsifié les présente directement comme en-tête.
    const uint16_t ports[] = {
        0x461f, 0x462f, 0x463f, 0x466e, 0x8a1d, 0x8a1f, 0x8a21, 0x8a23,
        0x9a23, 0x9a25, 0x9a27, 0x9a29, 0x9a2b, 0x9a2d, 0x9a2f, 0x9a31,
        0xa72f, 0xa73f, 0xa76e,
    };
    for (unsigned n=0; n<=sizeof ports / sizeof ports[0]; ++n) {
        bool i=n==0;
        f.ident=i?0x139b10de:((UINT32)ports[n-1]<<16)|0x8086;
        unsigned h=i?0x600:0xa00;
        q=p; q.lectures=0; q.interdit=h+8;
        q.mots[64]=(h<<20)|0x10003;
        q.mots[h/4]=((h+8)<<20)|(i?0x1000b:0x1001d);
        nova_notation_pcie((struct nova_cfg){.io=&q},&f,0,&o);
        assert(o.etat==6 && !o.acs);
        q.mots[64]=((h+8)<<20)|0x10003;
        nova_notation_pcie((struct nova_cfg){.io=&q},&f,0,&o);
        assert(o.etat==6);
        q.mots[64]=((h+4)<<20)|0x10003;
        q.mots[h/4+1]=0x1000d;
        nova_notation_pcie((struct nova_cfg){.io=&q},&f,0,&o);
        assert(o.etat==6);
        q.mots[64]=(h<<20)|0x10003;
        q.mots[h/4]=i?0x9001000b:0x1001d;
        q.interdit=0x900;
        nova_notation_pcie((struct nova_cfg){.io=&q},&f,0,&o);
        assert(o.etat==(i?6:2));
    }
    p.lectures=0; p.mots[4/4]=4;
    nova_notation_pcie((struct nova_cfg){.io=&p},&f,2,&o); assert(o.etat==1 && o.commande==4 && !o.acs);
}
