// SPDX-License-Identifier: MIT
// Compiler avec les en-têtes du chargeur reconstruit par chargeur.sh.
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
static void *ext_mem_alloc(size_t n) { return calloc(1,n); }
#include "nova_a8.h"

static EFI_STATUS EFIAPI allouer(EFI_MEMORY_TYPE type, UINTN n, void **p) {
    assert(type==EfiLoaderData); *p=calloc(1,n); return *p ? 0 : EFI_OUT_OF_RESOURCES;
}
static EFI_STATUS EFIAPI liberer(void *p) {free(p);return 0;}
static EFI_STATUS EFIAPI sans_carte(UINTN *n, EFI_MEMORY_DESCRIPTOR *m, UINTN *cle,
                                    UINTN *pas, UINT32 *rev) {
    (void)n;(void)m;(void)cle;(void)pas;(void)rev;
    return EFI_NOT_FOUND;
}
static EFI_PCI_IO_PROTOCOL io;
static unsigned refuse, lectures;
static bool instable;
static EFI_STATUS EFIAPI pci(EFI_PCI_IO_PROTOCOL *p, EFI_PCI_IO_PROTOCOL_WIDTH largeur,
                             UINT32 off, UINTN n, void *val) {
    assert(p==&io && n==1 && largeur==EfiPciIoWidthUint32);
    if (off==refuse) return EFI_DEVICE_ERROR;
    uint32_t v=0;
    if (off==0x60) {
        v=0xe0000001;
        if (instable && lectures++) v^=0x10000000;
    } else if (off==0x48) v=0xfed10001;
    else assert(off==0x64 || off==0x4c);
    memcpy(val,&v,4); return 0;
}
static EFI_STATUS EFIAPI ouvrir(EFI_HANDLE h, EFI_GUID *guid, void **out) {
    EFI_GUID attendu=EFI_PCI_IO_PROTOCOL_GUID;
    assert(h==&io && !memcmp(guid,&attendu,sizeof attendu));
    *out=&io;return 0;
}
static void tables(void) {
    const unsigned largeurs[]={2,4,8}, numeros[]={0x88,0x87,0x8a};
    for (unsigned i=0;i<3;i++) {
        unsigned w=largeurs[i],n=6+5*w;
        uint8_t d[48]={0};
        d[0]=numeros[i];d[1]=n-3;d[3]=2;d[6+2*w]=88;d[6+4*w]=89;d[n]=0x79;
        struct nova_liste l={.limite=1024};
        assert(nova_fenetres(d,n+2,&l,true) && l.cause==0);
        assert(!nova_fenetres(d,n+1,&l,true) && l.cause==1);
        d[n+1]=1;assert(!nova_fenetres(d,n+2,&l,true) && l.cause==9);
        d[n+1]=0;d[6+2*w]=90;
        assert(!nova_fenetres(d,n+2,&l,true) && l.cause==5);
        d[6+3*w]=1;assert(!nova_fenetres(d,n+2,&l,true) && l.cause==4);
        d[0]=0x89;assert(!nova_fenetres(d,n+2,&l,true) && l.cause==2);
        free(l.entrees);
    }
    struct nova_liste l={.limite=400};
    for (unsigned i=0;i<400;i++) assert(nova_extent_add(&l,4096*i,4096,true));
    assert(!nova_extent_add(&l,0,1,true) && l.plein);
    for (unsigned i=0;i<400;i++) assert(nova_u64(l.sortie+16*i)==4096*i);
    free(l.sortie);
}
static uint8_t *descripteur;
static unsigned appels;
static bool incoherent, uefi, liste_vide, forcer_vide;
static uint8_t somme_fin;
static EFI_STATUS EFIAPI carte_bar(UINTN *n, EFI_MEMORY_DESCRIPTOR *m, UINTN *cle,
                                   UINTN *pas, UINT32 *rev) {
    (void)cle;(void)rev;
    *pas=sizeof(*m);*n=*pas;
    if (!m) return EFI_BUFFER_TOO_SMALL;
    *m=(EFI_MEMORY_DESCRIPTOR){.Type=EfiBootServicesData,
        .PhysicalStart=(uintptr_t)descripteur & ~4095ull,.NumberOfPages=2};
    return 0;
}
static EFI_STATUS EFIAPI config_bar(EFI_PCI_IO_PROTOCOL *p, EFI_PCI_IO_PROTOCOL_WIDTH w,
                                    UINT32 off, UINTN n, void *val) {
    const uint32_t mots[]={0x80000004,1,0x90000000,0x401,0,0};
    assert(p==&io && w==EfiPciIoWidthUint32 && n==1 && off>=16 && off<=36);
    memcpy(val,mots+(off-16)/4,4); return 0;
}
static EFI_STATUS EFIAPI attributs(EFI_PCI_IO_PROTOCOL *p,UINT8 index,UINT64 *caps,void **rep) {
    assert(p==&io && !caps && rep);
    if ((index>1 && liste_vide) || forcer_vide) {
        descripteur=calloc(1,2);
        descripteur[0]=0x79; descripteur[1]=somme_fin;
        *rep=descripteur;
        return EFI_SUCCESS;
    }
    if (index>1) return EFI_UNSUPPORTED;
    uint64_t base=index ? 0x90000000u : 0x180000000ull, len=4096,align=len-1;
    if (incoherent && index) base+=4096;
    if (uefi) align=base+len-1;
    assert(index==appels++);
    descripteur=calloc(1,48); *rep=descripteur;
    descripteur[0]=0x8a;descripteur[1]=43;descripteur[46]=0x79;
    memcpy(descripteur+14,&base,8);memcpy(descripteur+22,&align,8);memcpy(descripteur+38,&len,8);
    return 0;
}
static void barres_mixtes(struct nova_a8_rapport *r) {
    io.Pci.Read=config_bar; io.GetBarAttributes=attributs; gBS->GetMemoryMap=carte_bar;
    struct nova_liste l={.limite=16};
    assert(nova_barres(r,&io,0,&l) && l.pci==2 && appels==2);
    assert(nova_u64(l.sortie)==0x180000000ull && nova_u64(l.sortie+16)==0x90000000u);
    uefi=true;appels=0;l.pci=0;
    assert(nova_barres(r,&io,0,&l) && l.pci==2 && appels==2);
    liste_vide=true;
    for (unsigned i=0;i<2;i++) {
        somme_fin=i ? 0x87 : 0;
        appels=0;l.pci=0;
        assert(nova_barres(r,&io,0,&l) && l.pci==2);
        assert(nova_u64(l.sortie)==0x180000000ull && nova_u64(l.sortie+16)==0x90000000u);
    }
    somme_fin=1;appels=0;l.pci=0;
    assert(!nova_barres(r,&io,0,&l) && r->etape==16 && l.cause==9);
    somme_fin=0;forcer_vide=true;l.pci=0;
    assert(!nova_barres(r,&io,0,&l) && r->etape==16 && l.cause==8 && !l.pci);
    assert(l.erreur.magic==NOVA_ERREUR_BRUTE && l.erreur.a==0x80000004 &&
           l.erreur.b==1 && l.erreur.c==0x10079);
    forcer_vide=false;liste_vide=false;
    incoherent=true;appels=0;l.pci=0;
    assert(!nova_barres(r,&io,0,&l) && r->etape==17 && r->detail==0x118);
    free(l.entrees); free(l.sortie);
}
#include "test_normalisation_pci.h"
#include "../collecte-pci/cas-limites.h"
int main(void) {
    gBS->AllocatePool=allouer;gBS->FreePool=liberer;gBS->GetMemoryMap=sans_carte;
    assert(nova_fixtures_collecte());
    gBS->HandleProtocol=ouvrir;io.Pci.Read=pci;
    tables();
    cas_normalisation();
    EFI_HANDLE enfant=&io;
    struct nova_a8_rapport *r=calloc(1,sizeof(*r)+sizeof(r->pci[0]));
    assert(r);r->nombre=1;r->pci[0].classe=0x06000001;
    const uint32_t profils[]={0x29c08086,0x19108086,0x9a148086};
    for (size_t i=0;i<3;i++) {
        struct nova_liste l={0};
        r->pci[0].ident=profils[i];
        nova_ressources(r,&enfant,&l);
        assert(r->etape==4 && r->hote==4 && r->pcie==0xe0000001 && !l.sortie);
        assert(r->mch==(i ? 0xfed10001u : 0));
    }
    EFI_GUID guid=EFI_PCI_IO_PROTOCOL_GUID;
    refuse=0x48;nova_hote(r,&enfant,&guid);assert(r->hote==5 && r->pcie==0xe0000001);
    refuse=0x64;nova_hote(r,&enfant,&guid);assert(r->hote==2);
    refuse=0;instable=true;nova_hote(r,&enfant,&guid);assert(r->hote==3);
    r->pci[0].ident=0x12345678;nova_hote(r,&enfant,&guid);assert(r->hote==1);
    barres_mixtes(r);
    free(r);
}
