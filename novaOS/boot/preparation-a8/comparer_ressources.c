// SPDX-License-Identifier: MIT
// Même tableau d'octets envoyé au parcours de descripteurs de chaque révision.
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <efi.h>
static EFI_BOOT_SERVICES services;
EFI_BOOT_SERVICES *gBS=&services;
EFI_RUNTIME_SERVICES *gRT;
EFI_SYSTEM_TABLE *gST;
static void *ext_mem_alloc(size_t n) { return calloc(1,n); }
#include "nova_a8.h"

static size_t courant,pic;
static EFI_STATUS EFIAPI allouer(EFI_MEMORY_TYPE type,UINTN taille,void **p) {
    assert(type==EfiLoaderData);
    size_t *bloc=malloc(sizeof(*bloc)+taille);
    assert(bloc); *bloc=taille; *p=bloc+1;
    courant+=taille; if (courant>pic) pic=courant;
    return EFI_SUCCESS;
}
static EFI_STATUS EFIAPI liberer(void *p) {
    size_t *bloc=(size_t *)p-1;
    courant-=*bloc; free(bloc);
    return EFI_SUCCESS;
}
static uint64_t horloge(void) {
    struct timespec t;
    assert(clock_gettime(CLOCK_MONOTONIC,&t)==0);
    return t.tv_sec*1000000000ull+t.tv_nsec;
}
static void verifier(const char *nom,const uint8_t *d,size_t n,bool racine,bool attendu) {
    pic=0;uint64_t debut=horloge();
    for (unsigned i=0;i<10000;i++) {
        struct nova_liste l={.limite=64};
        assert(nova_fenetres(d,n,&l,racine)==attendu);
        if (l.sortie) liberer(l.sortie);
#ifdef MESURE_NOUVELLE
        if (l.entrees) liberer(l.entrees);
#endif
        assert(!courant);
    }
    printf("%s %s repetitions=10000 pic_pool=%zu duree_ns=%llu\n",
           nom,attendu ? "accepte" : "refuse",pic,(unsigned long long)(horloge()-debut));
}
static void qword(uint8_t *p,uint64_t v) { memcpy(p,&v,8); }
int main(int argc,char **argv) {
    gBS->AllocatePool=allouer;gBS->FreePool=liberer;
#ifdef MESURE_NOUVELLE
    const bool corrige=true;
    if (argc==2 && !strcmp(argv[1],"--projection")) {
        // Fenêtre DWord sans propriétaire attesté et bus racine UEFI.
        uint8_t d[74]={0x87,23,0,0};
        uint32_t base=0x218000, fin=base+4095, len=4096;
        memcpy(d+10,&base,4); memcpy(d+14,&fin,4); memcpy(d+22,&len,4);
        d[26]=0x8a; d[27]=43; d[29]=2; qword(d+48,88); qword(d+64,89); d[72]=0x79;
        struct nova_liste l={.limite=64};
        assert(nova_fenetres(d,sizeof d,&l,true) && l.pci==1 && l.constats==1);
        assert(fwrite(l.sortie,16,1,stdout)==1);
        liberer(l.entrees); liberer(l.sortie);
        return 0;
    }
#else
    (void)argc; (void)argv;
    const bool corrige=false;
#endif
    uint8_t d[94]={0x8a,43,0,0,0,6};
    qword(d+6,64);qword(d+14,0x140000000);qword(d+22,0x14fffffff);qword(d+38,1u<<28);
    d[46]=0x79;
    verifier("BAR_GPU_fin_UEFI",d,48,false,corrige);
    qword(d+22,0xfffffff);verifier("BAR_GPU_masque_EDK",d,48,false,true);
    qword(d+22,0x1234);verifier("BAR_GPU_contradiction",d,48,false,false);
    qword(d+22,0x14fffffff);qword(d+38,1u<<20);
    d[46]=0x8a;d[47]=43;d[49]=2;qword(d+46+22,88);qword(d+46+38,89);d[92]=0x79;
    verifier("fenetre_allocation_bornee",d,sizeof d,true,corrige);
    d[4]=12;verifier("fenetre_fixe_contradictoire",d,sizeof d,true,false);
}
