// SPDX-License-Identifier: MIT
// Journal descriptif distinct de NVPCIR02. Aucune entrée ne confère un droit.
struct nova_trace { uint8_t *p; size_t n, capacite; bool plein; };
struct nova_tlv { uint8_t type, cause; uint16_t index; uint32_t taille; uint64_t statut; };
_Static_assert(sizeof(struct nova_tlv)==16, "TLV x64");
static void nova_note(struct nova_trace *t, unsigned type, unsigned cause, unsigned index,
                      EFI_STATUS statut, const void *data, size_t n) {
    if (t->plein) return;
    if (n>NOVA_BUDGET_REMIS || sizeof(struct nova_tlv)+n>NOVA_BUDGET_REMIS-t->n) {
        t->plein=true; return;
    }
    size_t besoin=t->n+sizeof(struct nova_tlv)+n;
    if (besoin>t->capacite) {
        size_t cap=t->capacite ? t->capacite : 1024;
        while (cap<besoin) cap*=2;
        uint8_t *p=NULL;
        if (gBS->AllocatePool(EfiLoaderData,cap,(void **)&p)) { t->plein=true; return; }
        if (t->p) { memcpy(p,t->p,t->n); gBS->FreePool(t->p); }
        t->p=p; t->capacite=cap;
    }
    struct nova_tlv h={type,cause,index,n,statut};
    memcpy(t->p+t->n,&h,sizeof h);
    if (n) memcpy(t->p+t->n+sizeof h,data,n);
    t->n=besoin;
}

// Pour les protocoles PCI, la taille du pool n'est pas fournie. Lire seulement
// les formes standard de taille vérifiée. Stopper cette liste au premier format
// dont on ne peut borner la charge utile. Ne jamais copier le reste d'une page.
static void nova_octets(struct nova_trace *t,const uint8_t *p,size_t n,bool racine) {
    unsigned somme=0; bool attendu=false;
    while (!t->plein && n) {
        if (p[0]==0x79 && n>=2) {
            unsigned cause=p[1] && ((somme+p[0]+p[1])&255) ? 9 : attendu ? 0 : 8;
            nova_note(t,5,cause,0,0,p,2); return;
        }
        size_t taille=0;
        switch (p[0]) {
            case 0x81: taille=12; break;
            case 0x85: taille=20; break;
            case 0x86: taille=12; break;
            case 0x87: taille=26; break;
            case 0x88: taille=16; break;
            case 0x8a: taille=46; break;
            case 0x8b: taille=56; break;
        }
        size_t hdr=p[0]&128 ? 3 : 1;
        if (!taille || n<hdr || n<taille || nova_entier(p+1,2)!=taille-3) {
            nova_note(t,6,!taille?2:1,0,0,p,n<hdr?n:hdr); return;
        }
        struct nova_ressource r;
        size_t pas=0;
        unsigned cause=nova_normaliser(p,taille,racine?NOVA_CONFIGURATION:NOVA_BAR,&r,&pas);
        nova_note(t,4,cause,0,0,p,taille);
        if (!cause && r.espace==(racine?2:0)) attendu=true;
        for (size_t j=0;j<taille;j++) somme+=p[j];
        n-=taille; p+=taille;
    }
    nova_note(t,6,1,0,0,NULL,0);
}

static void nova_liste_brute(struct nova_trace *t,void *p,bool racine) {
    struct nova_carte m={0};
    size_t n=nova_carte_efi(&m)?nova_disponible(&m,p,false):0;
    if (n) nova_octets(t,p,n>NOVA_BUDGET_REMIS?NOVA_BUDGET_REMIS:n,racine);
    else nova_note(t,6,7,0,0,NULL,0);
    if (m.p) gBS->FreePool(m.p);
}
static void nova_collecter_bus(struct nova_trace *t,bool racine,EFI_HANDLE **racines,UINTN *nr) {
    EFI_GUID root=EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL_GUID, pci=EFI_PCI_IO_PROTOCOL_GUID;
    EFI_GUID dp=EFI_DEVICE_PATH_PROTOCOL_GUID;
    EFI_HANDLE *hs=NULL; UINTN count=0;
    EFI_STATUS s=gBS->LocateHandleBuffer(ByProtocol,racine?&root:&pci,NULL,&count,&hs);
    nova_note(t,1,racine,0,s,&count,sizeof count);
    if (s || !hs) return;
    if (racine) {*racines=hs; *nr=count;}
    for (UINTN i=0;i<count && !t->plein;i++) {
        if (i>UINT16_MAX) {t->plein=true;break;}
        void *desc=NULL;
        if (racine) {
            EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL *io=NULL;
            s=gBS->HandleProtocol(hs[i],&root,(void **)&io);
            nova_note(t,2,0,i,s,io && !s?&io->SegmentNumber:NULL,io && !s?4:0);
            if (s || !io) continue;
            s=io->Configuration?io->Configuration(io,&desc):EFI_UNSUPPORTED;
            nova_note(t,3,1,0,s,NULL,0);
            if (!s) nova_liste_brute(t,desc,true);
            continue;
        }
        EFI_PCI_IO_PROTOCOL *io=NULL;
        s=gBS->HandleProtocol(hs[i],&pci,(void **)&io);
        if (s || !io) {
            nova_note(t,7,0,i,s?s:EFI_NOT_FOUND,NULL,0); continue;
        }
        UINTN loc[4]={0};
        s=io->GetLocation?io->GetLocation(io,loc,loc+1,loc+2,loc+3):EFI_UNSUPPORTED;
        nova_note(t,7,0,i,s,s?NULL:loc,s?0:sizeof loc);
        if (!io->Pci.Read) {nova_note(t,6,7,0,EFI_UNSUPPORTED,NULL,0);continue;}
        // Chemin de la racine sans publier d'adresse de handle.
        EFI_DEVICE_PATH_PROTOCOL *path=NULL; EFI_HANDLE parent=NULL;
        s=gBS->HandleProtocol(hs[i],&dp,(void **)&path);
        if (!s && path) s=gBS->LocateDevicePath(&root,&path,&parent);
        UINTN numero=0;
        while (numero<*nr && (*racines)[numero]!=parent) numero++;
        if (!s && (!parent || numero==*nr)) s=EFI_NOT_FOUND;
        nova_note(t,10,0,0,s,s?NULL:&numero,s?0:sizeof numero);
        uint32_t cfg[16]={0}; bool ok[16]={false};
        for (unsigned j=0;j<16;j++) {
            s=io->Pci.Read(io,EfiPciIoWidthUint32,j*4,1,&cfg[j]);
            ok[j]=!s; nova_note(t,8,0,j*4,s,s?NULL:&cfg[j],s?0:4);
        }
        if (!ok[3]) continue;
        unsigned hdr=(cfg[3]>>16)&127, slots=hdr==1?2:hdr==0?6:0;
        // Interroger chaque index du protocole indépendamment du décodage des
        // DWORD de configuration. L'offset associé est seulement une hypothèse
        // vérifiable sur les octets et les bases, jamais une autorisation.
        unsigned dword=0;
        for (unsigned index=0;index<slots;index++) {
            uint32_t position=dword<slots ? 16+4*dword : UINT32_MAX;
            desc=NULL;
            s=io->GetBarAttributes?io->GetBarAttributes(io,index,NULL,&desc):EFI_UNSUPPORTED;
            nova_note(t,3,0,index,s,&position,sizeof position);
            if (!s) {
                nova_liste_brute(t,desc,false);
                if (desc) gBS->FreePool(desc);
            }
            if (dword<slots) {
                if (!ok[4+dword]) dword=slots;
                else dword+=(cfg[4+dword]&7)==4 ? 2 : 1;
            }
        }
    }
    if (!racine) gBS->FreePool(hs);
}
static struct nova_trace nova_trace_initiale;
static bool nova_trace_active;
static void nova_refus_brut(const uint8_t *p,size_t n,bool racine,unsigned cause) {
    if (!nova_trace_active) return;
    nova_note(&nova_trace_initiale,11,cause,racine,0,NULL,0);
    if (p && n) nova_octets(&nova_trace_initiale,p,n,racine);
}
#ifdef NOVA_COLLECTE_FIXTURES
#include "nova_tests_collecte.h"
#endif
static void *nova_collecte(const struct nova_a8_rapport *r) {
    struct nova_trace t=nova_trace_initiale;
    nova_trace_active=false;
#ifdef NOVA_COLLECTE_FIXTURES
    nova_note(&t,12,nova_fixtures_collecte()?0:1,0,0,NULL,0);
#endif
    nova_note(&t,9,0,0,0,r,136);
    EFI_HANDLE *racines=NULL; UINTN nr=0;
    if (r->confiance==1 || r->confiance==2) {
        nova_collecter_bus(&t,true,&racines,&nr);
        nova_collecter_bus(&t,false,&racines,&nr);
    } else nova_note(&t,6,7,0,EFI_ACCESS_DENIED,NULL,0);
    if (racines) gBS->FreePool(racines);
    uint8_t *out=ext_mem_alloc(16+t.n);
    memcpy(out,"NVPCID01",8);
    uint32_t n=16+t.n, perte=t.plein;
    memcpy(out+8,&n,4); memcpy(out+12,&perte,4);
    if (t.p) {memcpy(out+16,t.p,t.n);gBS->FreePool(t.p);}
    return out;
}
