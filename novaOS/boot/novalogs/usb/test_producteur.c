// SPDX-License-Identifier: MIT
// En-têtes EFI x64 identiques à ceux du binaire testé. Aucun service réel.
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <efi.h>
static EFI_BOOT_SERVICES services;
EFI_BOOT_SERVICES *gBS=&services;
EFI_RUNTIME_SERVICES *gRT;
EFI_SYSTEM_TABLE *gST;
static void *ext_mem_alloc(size_t n) {return calloc(1,n);}
#include "nova_a8.h"

static _Alignas(4096) unsigned char code[4096];
static _Alignas(4096) struct {
    EFI_LOADED_IMAGE_PROTOCOL img;
    EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL root;
    void *fonctions[4];
} donnees;
static unsigned etape;
static bool attribue;
static void *racine=&donnees.root;
EFI_HANDLE nova_usb_parent(uint64_t b,uint64_t n) {return b==0x40000000 && n==0x10000 ? racine : NULL;}
void nova_usb_etape(unsigned e) {etape=e;}
void nova_usb_producteur(uint64_t b,uint64_t n) {assert(b==0x40000000 && n==0x10000);attribue=true;}
void nova_usb_bar_validee(EFI_PCI_IO_PROTOCOL *io,uint64_t b,uint64_t c,uint64_t n,void *p)
{(void)io;(void)b;(void)c;(void)n;(void)p;}
void nova_usb_gcd(uint64_t b,uint64_t n,uint64_t caps,uint64_t at,uint32_t t,void *i,void *p)
{(void)b;(void)n;(void)caps;(void)at;(void)t;(void)i;(void)p;}
bool nova_usb_attend_pairs(void) {return false;}
void nova_usb_garder_pairs(uint32_t *p,size_t n) {(void)p;(void)n;abort();}
static EFI_STATUS EFIAPI ouvrir(EFI_HANDLE h,EFI_GUID *g,void **p) {
    (void)g;
    if (h!=&donnees.img && h!=&donnees.root && h!=donnees.fonctions) return EFI_NOT_FOUND;
    *p=h;return 0;
}
static unsigned scenario, tours;
static EFI_STATUS EFIAPI lire_pont(EFI_PCI_IO_PROTOCOL *io,EFI_PCI_IO_PROTOCOL_WIDTH w,
                                   UINT32 off,UINTN n,void *p) {
    (void)io;
    assert(w==EfiPciIoWidthUint32 && n==1);
    uint32_t v=0;
    switch(off) {
        case 0: v=(scenario==1 ? UINT32_MAX : 0x000c1b36);break;
        case 0x24: v=(scenario==3 ? 0x00010001 : 0x0001fff1);break;
        case 0x28:
            if (scenario==2) return EFI_DEVICE_ERROR;
            v=(scenario==4 && tours++ ? 1 : UINT32_MAX);break;
        case 0x2c:v=(scenario==5 ? UINT32_MAX : 0);break;
        default:abort();
    }
    memcpy(p,&v,sizeof(v));return EFI_SUCCESS;
}
int main(void) {
    _Static_assert(sizeof(donnees)<=4096,"fixture: une page de donnees");
    EFI_MEMORY_DESCRIPTOR desc[2]={{0}};
    desc[0].Type=EfiBootServicesCode;desc[0].PhysicalStart=(uintptr_t)code;desc[0].NumberOfPages=1;
    desc[1].Type=EfiBootServicesData;desc[1].PhysicalStart=(uintptr_t)&donnees;desc[1].NumberOfPages=1;
    struct nova_carte carte={(uint8_t *)desc,sizeof(desc),sizeof(desc[0])};
    services.HandleProtocol=ouvrir;
    EFI_PCI_IO_PROTOCOL io={0};
    io.Pci.Read=lire_pont;
    for (scenario=0;scenario<6;scenario++) {
        uint32_t bas=0,haut=0;
        tours=0;
        assert(nova_fenetre_pref64(&io,scenario==3 ? 0x00010001 : 0x0001fff1,&bas,&haut)==(scenario==0));
    }
    for (unsigned cas=0;cas<12;cas++) {
        struct nova_entree es[2]={{0}};
        es[0].titulaire.racine=racine;
        es[0].r=(struct nova_ressource){.source=NOVA_CONFIGURATION,.role=NOVA_PRODUITE,.hote=0x40000000,.longueur=0x200000};
        es[1]=es[0];
        struct nova_liste l={.racines_fin=1,.entrees=es};
        struct nova_gcd e={.base=0x40000000,.taille=0x10000,.type=3,.capacites=1,.image=&donnees.img};
        donnees.img=(EFI_LOADED_IMAGE_PROTOCOL){.Revision=EFI_LOADED_IMAGE_PROTOCOL_REVISION,
            .ImageCodeType=EfiBootServicesCode,.ImageBase=code,.ImageSize=4096};
        donnees.root=(EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL){.ParentHandle=donnees.fonctions,.Configuration=(void *)(code+16)};
        donnees.root.Mem.Read=(void *)(code+24);donnees.root.Pci.Read=(void *)(code+32);
        for(unsigned j=0;j<4;j++) donnees.fonctions[j]=code+64+j;
        switch(cas) {
            case 1: e.appareil=&donnees;break;
            case 2: e.attributs=EFI_MEMORY_RUNTIME;break;
            case 3: e.image=code;break;
            case 4: es[0].r.role=NOVA_INDETERMINEE;break;
            case 5: l.racines_fin=2;break;
            case 6: es[0].titulaire.racine=code;break;
            case 7: donnees.root.ParentHandle=NULL;break;
            case 8: donnees.fonctions[1]=code+sizeof(code);break;
            case 9: donnees.root.Pci.Read=(void *)&donnees;break;
            case 10: es[0].r.translation=4096;break;
            case 11: donnees.img.ImageSize=0;break;
        }
        attribue=false;etape=0;
        nova_usb_identifier_producteur(&carte,&l,&e);
        assert(attribue==(cas==0));
        if (attribue) assert(etape==7);
    }
    return 0;
}
