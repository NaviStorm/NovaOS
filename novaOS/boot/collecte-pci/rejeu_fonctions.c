// SPDX-License-Identifier: MIT
// Adaptateur hôte. Aucun accès à un bus. Les appels reproduisent exclusivement
// des lectures enregistrées. Les listes fournies par le frontal se terminent au End Tag.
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

struct donnee { const uint8_t *p; size_t n; EFI_STATUS statut; };
static const struct donnee *barres;
static const uint32_t *registres;
static uint32_t disponibles;
static void *pool_bar;
static size_t taille_bar;
static struct nova_liste liste;
static EFI_PCI_IO_PROTOCOL io;

static EFI_STATUS EFIAPI allouer(EFI_MEMORY_TYPE type,UINTN n,void **p) {
    (void)type; *p=calloc(1,n); return *p ? EFI_SUCCESS : EFI_OUT_OF_RESOURCES;
}
static EFI_STATUS EFIAPI liberer(void *p) {
    if (p==pool_bar) pool_bar=NULL;
    free(p); return EFI_SUCCESS;
}
static EFI_STATUS EFIAPI carte(UINTN *n,EFI_MEMORY_DESCRIPTOR *m,UINTN *cle,UINTN *pas,UINT32 *rev) {
    (void)cle; (void)rev;
    *pas=sizeof(*m); *n=*pas;
    if (!m) return EFI_BUFFER_TOO_SMALL;
    if (!pool_bar) return EFI_NOT_FOUND;
    *m=(EFI_MEMORY_DESCRIPTOR){.Type=EfiBootServicesData,.PhysicalStart=(uintptr_t)pool_bar,
                               .NumberOfPages=(taille_bar+4095)/4096};
    return EFI_SUCCESS;
}
static EFI_STATUS EFIAPI lire(EFI_PCI_IO_PROTOCOL *p, EFI_PCI_IO_PROTOCOL_WIDTH largeur,
                              UINT32 off,UINTN n,void *val) {
    if (p!=&io || largeur!=EfiPciIoWidthUint32 || n!=1 || off%4 || off>=64 ||
        !(disponibles & (1u<<(off/4)))) return EFI_UNSUPPORTED;
    memcpy(val,&registres[off/4],4); return EFI_SUCCESS;
}
static EFI_STATUS EFIAPI attributs(EFI_PCI_IO_PROTOCOL *p,UINT8 i,UINT64 *caps,void **data) {
    if (p!=&io || caps || i>=6) return EFI_INVALID_PARAMETER;
    const struct donnee *d=barres+i;
    *data=NULL;
    if (d->statut || !d->n) return d->statut;
    if (d->n>NOVA_BUDGET_REMIS || pool_bar) return EFI_DEVICE_ERROR;
    taille_bar=d->n;
    if (posix_memalign(&pool_bar,4096,(d->n+4095)&~(size_t)4095)) return EFI_OUT_OF_RESOURCES;
    memcpy(pool_bar,d->p,d->n); *data=pool_bar;
    return EFI_SUCCESS;
}

void demarrer(const struct nova_a8_pci *fonctions,size_t n) {
    services.AllocatePool=allouer; services.FreePool=liberer; services.GetMemoryMap=carte;
    io.Pci.Read=lire; io.GetBarAttributes=attributs;
    liste=(struct nova_liste){.limite=NOVA_BUDGET_REMIS/16,.fonctions=fonctions,.n_fonctions=n};
}

unsigned liste_initiale(const uint8_t *p,size_t n,bool racine) {
    struct nova_liste locale={.limite=NOVA_BUDGET_REMIS/16};
    bool ok=nova_fenetres(p,n,&locale,racine);
    free(locale.entrees); free(locale.sortie);
    return ok ? 0 : locale.cause;
}
unsigned racine(unsigned id,unsigned segment,const uint8_t *p,size_t n) {
    liste.titulaire=(struct nova_proprietaire){.racine=(void *)(uintptr_t)(id+1),.segment=segment};
    return nova_fenetres(p,n,&liste,true) ? 0 : liste.cause;
}
void fin_racines(void) { liste.racines_fin=liste.nombre; }

unsigned fonction(size_t i,unsigned parent,const uint32_t *cfg,uint32_t masque,const struct donnee *bars,uint16_t *detail) {
    if (i>=liste.n_fonctions) return 9u<<16;
    const struct nova_a8_pci *f=liste.fonctions+i;
    void *handle=(void *)(uintptr_t)(parent+1);
    bool couvert=false;
    for (size_t j=0;j<liste.racines_fin;j++) {
        const struct nova_entree *e=liste.entrees+j;
        if (e->r.espace==2 && e->titulaire.segment==f->segment &&
            f->bus>=e->r.pci && f->bus-e->r.pci<e->r.longueur) {
            if (e->titulaire.racine!=handle) return 9u<<16;
            couvert=true;
        }
    }
    if (!couvert || f->header>1) return 9u<<16;
    liste.titulaire=(struct nova_proprietaire){handle,f->segment,f->bus,f->devfn,f->secondaire,f->dernier};
    registres=cfg;disponibles=masque;barres=bars;
    uint32_t rom;
    if (lire(&io,EfiPciIoWidthUint32,f->header?0x38:0x30,1,&rom)) return 10u<<16;
    if (rom&1) return 11u<<16;
    if (f->header && ((f->classe>>8)==0x060401 || !nova_fenetres_pont(&io,&liste))) return 12u<<16;
    struct nova_a8_rapport r={0};
    if (!nova_barres(&r,&io,f->header,&liste)) {
        *detail=r.detail;
        return (unsigned)r.etape<<16 | liste.cause;
    }
    return 0;
}
size_t nombre(void) { return liste.nombre; }
void entree(size_t i,uint64_t *v) {
    const struct nova_entree *e=liste.entrees+i;
    v[0]=e->r.source;v[1]=e->r.espace;v[2]=e->r.role;v[3]=e->r.hote;
    v[4]=e->r.pci;v[5]=e->r.longueur;v[6]=e->r.translation;
    v[7]=e->titulaire.segment;v[8]=e->titulaire.bus;v[9]=e->titulaire.devfn;
    v[10]=(uintptr_t)e->titulaire.racine-1;
}
bool ancetre(size_t p,size_t e) {return nova_parent(&liste,liste.entrees+p,liste.entrees+e);}
void terminer(void) { free(liste.entrees); free(liste.sortie); liste=(struct nova_liste){0}; }
