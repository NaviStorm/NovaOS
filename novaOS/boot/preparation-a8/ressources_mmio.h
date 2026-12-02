// SPDX-License-Identifier: MIT
// Annexe de provenance avant EBS, pour lectures CPU. La table DXE (PI 1.8)
// et les descripteurs du pont sont consultés sans allocation de ressource PCI.
struct nova_extent { uint64_t base, longueur; };
struct nova_liste {
    uint8_t *sortie;
    size_t capacite, limite, pci, mmio, interdits;
    bool plein;
    uint8_t cause;
};
static uint64_t nova_u64(const void *p) { uint64_t v; memcpy(&v,p,8); return v; }
static bool nova_place(struct nova_liste *l) {
    size_t utilises=l->pci+l->mmio+l->interdits;
    if (utilises<l->capacite) return true;
    size_t n=l->capacite ? 2*l->capacite : 16;
    if (n>l->limite) n=l->limite;
    void *p=NULL;
    if (n<=utilises || gBS->AllocatePool(EfiLoaderData,16*n,&p)) {
        l->plein=true;
        return false;
    }
    if (l->sortie) { memcpy(p,l->sortie,16*utilises); gBS->FreePool(l->sortie); }
    l->sortie=p; l->capacite=n;
    return true;
}
static bool nova_extent_add(struct nova_liste *l, uint64_t base, uint64_t len, bool pci) {
    if (!len || base > UINT64_MAX-len || !nova_place(l)) return false;
    struct nova_extent r={base,len};
    memcpy(l->sortie+16*(l->pci+l->mmio), &r, 16);
    if (pci) l->pci++; else l->mmio++;
    return true;
}

struct nova_carte { uint8_t *p; UINTN n, pas; };
static bool nova_carte_efi(struct nova_carte *m) {
    UINTN cle=0; UINT32 rev=0;
    if (gBS->GetMemoryMap(&m->n,NULL,&cle,&m->pas,&rev)!=EFI_BUFFER_TOO_SMALL ||
        m->pas<sizeof(EFI_MEMORY_DESCRIPTOR) || m->pas>1024 || m->n>(1u<<20)) return false;
    UINTN alloue=m->n+8*m->pas; m->n=alloue;
    if (gBS->AllocatePool(EfiLoaderData,alloue,(void **)&m->p)) return false;
    return !gBS->GetMemoryMap(&m->n,(void *)m->p,&cle,&m->pas,&rev) && m->n<=alloue &&
        m->pas>=sizeof(EFI_MEMORY_DESCRIPTOR) && m->pas<=1024 && m->n%m->pas==0;
}
// Un seul descripteur RAM lisible pour la plage entière. Ne jamais sonder un
// pointeur firmware pour découvrir jusqu'où ses données seraient accessibles.
static size_t nova_disponible(const struct nova_carte *m, const void *ptr, bool code) {
    uint64_t p=(uintptr_t)ptr;
    size_t n=0;
    if (!p) return 0;
    for (UINTN i=0;i<m->n;i+=m->pas) {
        EFI_MEMORY_DESCRIPTOR d;
        memcpy(&d,m->p+i,sizeof d);
        if (!d.NumberOfPages || d.NumberOfPages>(UINT64_MAX-d.PhysicalStart)/4096) return 0;
        uint64_t fin=d.PhysicalStart+4096*d.NumberOfPages;
        if (p<d.PhysicalStart || p>=fin) continue;
        bool type=code ? (d.Type==EfiBootServicesCode || d.Type==EfiRuntimeServicesCode) :
            (d.Type==EfiLoaderData || d.Type==EfiBootServicesData || d.Type==EfiRuntimeServicesData ||
             d.Type==EfiACPIReclaimMemory || d.Type==EfiACPIMemoryNVS ||
             d.Type==EfiBootServicesCode || d.Type==EfiRuntimeServicesCode);
        if (n || !type || (d.Attribute & EFI_MEMORY_RP) ||
            (code && (d.Attribute & EFI_MEMORY_XP))) return 0;
        n=fin-p;
    }
    return n;
}
// ACPI 6.6 §6.4.3.5. Le format de GetBarAttributes est spécifiquement QWORD.
static uint64_t nova_entier(const uint8_t *p, unsigned largeur) {
    uint64_t v=0;
    for (unsigned i=0;i<largeur;i++) v|=(uint64_t)p[i]<<(8*i);
    return v;
}
static bool nova_fenetres(const uint8_t *p, size_t n, struct nova_liste *l, bool racine) {
    bool bus=false, mem=false;
    const uint8_t *debut=p;
    for (;;) {
        l->cause=1;
        if (!p || n<2) return false;
        if (p[0]==0x79) {
            if (p[1]) {
                uint8_t somme=0;
                for (const uint8_t *q=debut;q<p+2;q++) somme+=*q;
                if (somme) {l->cause=9; return false;}
            }
            l->cause=8;
            if (!(racine ? bus : mem)) return false;
            l->cause=0;
            return true;
        }
        unsigned w=p[0]==0x8a ? 8 : p[0]==0x87 ? 4 : p[0]==0x88 ? 2 : 0;
        l->cause=2;
        if (!w || (!racine && w!=8)) return false;
        size_t longueur=6+5*w;
        l->cause=3;
        if (n<longueur || nova_entier(p+1,2)!=longueur-3 || p[3]>2) return false;
        uint64_t bas=nova_entier(p+6+w,w),haut=nova_entier(p+6+2*w,w);
        uint64_t tr=nova_entier(p+6+3*w,w),len=nova_entier(p+6+4*w,w);
        l->cause=4;
        if (tr || (p[4]&2) || (p[3]==0 && (p[5]&0x20))) return false;
        l->cause=5;
        if (!len || len>UINT64_MAX-bas) return false;
        if (racine && (haut<bas || haut-bas!=len-1)) return false;
        l->cause=6;
        if (!racine && (p[3]!=0 || (haut & (haut+1)) || (bas & haut))) return false;
        if (p[3]==0) {
            if (!nova_extent_add(l,bas,len,true)) return false;
            mem=true;
        }
        if (p[3]==2) { if (haut>255) return false; bus=true; }
        p+=longueur; n-=longueur;
    }
}

static bool nova_decrire(const void *p, struct nova_liste *l, bool racine) {
    struct nova_carte actuelle={0};
    l->cause=7;
    bool ok=false;
    if (nova_carte_efi(&actuelle)) {
        size_t n=nova_disponible(&actuelle,p,false);
        if (n) ok=nova_fenetres(p,n<NOVA_BUDGET_REMIS ? n : NOVA_BUDGET_REMIS,l,racine);
    }
    if (actuelle.p) gBS->FreePool(actuelle.p);
    return ok;
}

struct nova_gcd { uint64_t base,taille,capacites,attributs; uint32_t type,pad; EFI_HANDLE image,appareil; };
typedef EFI_STATUS (EFIAPI *nova_get_map)(UINTN *, struct nova_gcd **);
struct nova_dxe { EFI_TABLE_HEADER hdr; void *avant[6]; nova_get_map get_map; };
_Static_assert(sizeof(struct nova_gcd)==56 && __builtin_offsetof(struct nova_dxe,get_map)==72, "PI x64");
static bool nova_entete_pi(const struct nova_dxe *dxe, size_t disponible) {
    if (!dxe || disponible<sizeof(*dxe) || dxe->hdr.Signature!=0x565245535f455844ull ||
        dxe->hdr.HeaderSize<sizeof(*dxe) || dxe->hdr.HeaderSize>disponible ||
        dxe->hdr.HeaderSize>4096 || dxe->hdr.Reserved) return false;
    const uint8_t *octets=(const uint8_t *)dxe;
    uint32_t crc=UINT32_MAX;
    for (size_t i=0;i<dxe->hdr.HeaderSize;i++) {
        crc^=(i>=16 && i<20) ? 0 : octets[i];
        for (unsigned j=0;j<8;j++) crc=(crc>>1)^((0u-(crc&1))&0xedb88320u);
    }
    return ~crc==dxe->hdr.CRC32;
}
enum nova_pi { NOVA_PI_ABSENT, NOVA_PI_INVALIDE, NOVA_PI_COMPLET };
static bool nova_mmio_pi_libre(const struct nova_gcd *e) {
    const uint64_t incompatibles = EFI_MEMORY_RUNTIME | EFI_MEMORY_RP | 0x1e;
    return e->type == 3 && !e->appareil && !e->image && (e->capacites & 1) &&
        !(e->attributs & incompatibles) && !(e->base & 4095) && !(e->taille & 4095);
}
static enum nova_pi nova_ressources_pi(struct nova_carte *m,struct nova_liste *l,
                                      uint64_t pcie, uint8_t *ecam_reserve) {
    EFI_GUID guid={0x05ad34ba,0x6f02,0x4214,{0x95,0x2e,0x4d,0xa0,0x39,0x8e,0x2b,0xb9}};
    struct nova_dxe *dxe=NULL;
    if (gST->NumberOfTableEntries>SIZE_MAX/sizeof(EFI_CONFIGURATION_TABLE) ||
        nova_disponible(m,gST->ConfigurationTable,false)<gST->NumberOfTableEntries*sizeof(EFI_CONFIGURATION_TABLE))
        return NOVA_PI_ABSENT;
    for (UINTN i=0;i<gST->NumberOfTableEntries;i++) {
        EFI_CONFIGURATION_TABLE *t=&gST->ConfigurationTable[i];
        if (!memcmp(&guid,&t->VendorGuid,sizeof guid)) {
            if (dxe || !t->VendorTable) return NOVA_PI_INVALIDE;
            dxe=t->VendorTable;
        }
    }
    if (!dxe) return NOVA_PI_ABSENT;
    if (!nova_entete_pi(dxe,nova_disponible(m,dxe,false)) ||
        !nova_disponible(m,(void *)dxe->get_map,true)) return NOVA_PI_INVALIDE;
    struct nova_gcd *g=NULL; UINTN n=0;
    if (dxe->get_map(&n,&g) || !g) return NOVA_PI_INVALIDE;
    // Le service retourne un tableau alloué. Une nouvelle allocation peut
    // modifier la carte EFI; le pointeur et la longueur sont le contrat PI.
    struct nova_carte actuelle={0};
    bool ok=n && n<=SIZE_MAX/sizeof(*g) && nova_carte_efi(&actuelle) &&
        nova_disponible(&actuelle,g,false)>=n*sizeof(*g);
    uint64_t fin=0;
    for (UINTN i=0;ok && i<n;i++) {
        struct nova_gcd *e=&g[i];
        if (e->type>6 || !e->taille || e->base<fin || e->taille>UINT64_MAX-e->base) { ok=false; break; }
        fin=e->base+e->taille;
        // PI Reserved, UC et géométrie exacte du décodeur PCIEXBAR activé.
        // La plage reste interdite à toute autre lecture, notamment DRHD.
        unsigned taille=(pcie>>1)&7;
        if (e->type==1 && !e->appareil && (e->capacites&31)==1 &&
            !(e->attributs & (0x800000000000201eull)) && (pcie&1) && taille<=2 &&
            (pcie&~7ull)==e->base && e->taille==(0x10000000ull>>taille))
            *ecam_reserve=1;
        if (nova_mmio_pi_libre(e))
            ok=nova_extent_add(l,e->base,e->taille,false);
    }
    // Garder les exclusions séparément pour les opposer aussi aux décodeurs
    // chipset. Même une description affirmative de DMAR ne lève pas un conflit.
    for (UINTN i=0;ok && i<n;i++) {
        struct nova_gcd *e=&g[i];
        if (e->type!=0 && !nova_mmio_pi_libre(e)) {
            size_t k=l->pci+l->mmio+l->interdits;
            if (!nova_place(l)) {ok=false; break;}
            struct nova_extent r={e->base,e->taille};
            memcpy(l->sortie+16*k,&r,16);
            l->interdits++;
        }
    }
    if (actuelle.p) gBS->FreePool(actuelle.p);
    gBS->FreePool(g);
    return ok ? NOVA_PI_COMPLET : NOVA_PI_INVALIDE;
}
// Fenêtres de transfert d'un pont PCI type 1, lecture de configuration seule.
static bool nova_fenetres_pont(EFI_PCI_IO_PROTOCOL *io, struct nova_liste *l) {
    for (unsigned pref=0;pref<2;pref++) {
        uint32_t val;
        if (!nova_cfg32(io,pref ? 0x24 : 0x20,&val)) return false;
        uint32_t tb=val&15, th=(val>>16)&15;
        if (tb!=th || tb>pref) return false;
        uint64_t base=(uint64_t)(val&0xfff0)<<16;
        uint64_t haut=(val&0xfff00000u)|0xfffffu;
        if (tb==1) {
            uint32_t b,h;
            if (!nova_cfg32(io,0x28,&b) || !nova_cfg32(io,0x2c,&h)) return false;
            base|=(uint64_t)b<<32;
            haut|=(uint64_t)h<<32;
        }
        if (base<=haut && (haut==UINT64_MAX || !nova_extent_add(l,base,haut-base+1,true))) return false;
    }
    return true;
}

// Le profil décrit le pont hôte, indépendamment du constructeur du PC.
struct nova_profil { uint32_t ident; uint8_t config, mch; };
static const struct nova_profil nova_profils[]={
    {0x29c08086,0x60,0}, {0x19108086,0x60,0x48}, {0x9a148086,0x60,0x48}
};
static bool nova_paire(EFI_PCI_IO_PROTOCOL *io, unsigned off, uint64_t *val) {
    uint32_t lo,hi;
    if (!nova_cfg32(io,off,&lo) || !nova_cfg32(io,off+4,&hi)) return false;
    *val=(uint64_t)hi<<32 | lo;
    return true;
}
static void nova_hote(struct nova_a8_rapport *r, EFI_HANDLE *enfants, EFI_GUID *pci) {
    for (UINTN i=0;i<r->nombre;i++) {
        const struct nova_a8_pci *f=&r->pci[i];
        if (f->segment || f->bus || f->devfn || (f->classe>>8)!=0x060000) continue;
        r->hote=1;
        for (size_t j=0;j<sizeof(nova_profils)/sizeof(nova_profils[0]);j++) {
            const struct nova_profil *p=&nova_profils[j];
            if (p->ident!=f->ident) continue;
            EFI_PCI_IO_PROTOCOL *io=NULL;
            uint64_t a,b;
            r->hote=2;
            if (gBS->HandleProtocol(enfants[i],pci,(void **)&io) || !io ||
                !nova_paire(io,p->config,&a) || !nova_paire(io,p->config,&b)) return;
            if (a!=b) {r->hote=3; return;}
            r->pcie=a;
            r->hote=4;
            if (!p->mch) return;
            if (!nova_paire(io,p->mch,&a) || !nova_paire(io,p->mch,&b) || a!=b) {
                r->hote=5;
                return;
            }
            r->mch=a;
            return;
        }
    }
}

// j parcourt les DWORD de configuration. L'index de GetBarAttributes
// avance une fois par BAR, même lorsque son adresse occupe deux DWORD.
static bool nova_barres(struct nova_a8_rapport *r, EFI_PCI_IO_PROTOCOL *io,
                        unsigned entete, struct nova_liste *l) {
    unsigned barres=entete ? 2 : 6;
    for (unsigned j=0,index=0;j<barres;j++,index++) {
        UINT32 lo,hi=0;
        r->etape=13; r->detail=(index<<8) | (16+4*j);
        r->statut=io->Pci.Read(io,EfiPciIoWidthUint32,16+4*j,1,&lo);
        if (r->statut || lo==UINT32_MAX) return false;
        if (lo&1) continue;
        unsigned type=(lo>>1)&3;
        if (type==3) return false;
        if (type==2) {
            r->etape=14;
            if (++j>=barres) return false;
            r->statut=io->Pci.Read(io,EfiPciIoWidthUint32,16+4*j,1,&hi);
            if (r->statut) return false;
        }
        uint64_t base=((uint64_t)hi<<32)|(lo&~15u);
        if (!base) continue;
        void *p=NULL;
        r->etape=15;
        if (!io->GetBarAttributes) return false;
        r->statut=io->GetBarAttributes(io,index,NULL,&p);
        if (r->statut || !p) return false;
        size_t avant=l->pci;
        r->etape=16;
        bool ok=nova_decrire(p,l,false);
        gBS->FreePool(p);
        if (!ok) return false;
        r->etape=17;
        if (avant+1!=l->pci || nova_u64(l->sortie+16*avant)!=base) return false;
        uint64_t len=nova_u64(l->sortie+16*avant+8);
        uint64_t limite=type==1 ? (1ull<<20) : (1ull<<32);
        if ((len&(len-1)) || (base&(len-1)) ||
            (type!=2 && (base>=limite || len>limite-base))) return false;
    }
    return true;
}

static void nova_ressources(struct nova_a8_rapport *r, EFI_HANDLE *enfants, struct nova_liste *l) {
    struct nova_carte carte={0};
    EFI_GUID guid=EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL_GUID, pci=EFI_PCI_IO_PROTOCOL_GUID;
    EFI_HANDLE *racines=NULL; UINTN n=0;
    nova_hote(r,enfants,&pci);
    r->etape=4;
    if (!nova_carte_efi(&carte)) goto fin;
    r->etape=5;
    r->statut=gBS->LocateHandleBuffer(ByProtocol,&guid,NULL,&n,&racines);
    if (r->statut || !racines || !n) goto fin;
    for (UINTN i=0;i<n;i++) {
        EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL *root=NULL; void *p=NULL;
        r->etape=6; r->detail=i;
        r->statut=gBS->HandleProtocol(racines[i],&guid,(void **)&root);
        if (r->statut || !root || !root->Configuration) goto fin;
        r->segment=root->SegmentNumber;
        r->etape=7;
        r->statut=root->Configuration(root,&p);
        if (r->statut || !p) goto fin;
        r->etape=8;
        if (!nova_decrire(p,l,true)) goto fin;
    }
    for (UINTN i=0;i<r->nombre;i++) {
        EFI_PCI_IO_PROTOCOL *io=NULL;
        const struct nova_a8_pci *f=&r->pci[i];
        r->segment=f->segment; r->bus=f->bus; r->devfn=f->devfn;
        r->etape=9; r->detail=f->header;
        r->statut=gBS->HandleProtocol(enfants[i],&pci,(void **)&io);
        if (r->statut || !io || f->header>1) goto fin;
        uint32_t rom;
        r->etape=10; r->detail=f->header ? 0x38 : 0x30;
        if (!nova_cfg32(io,r->detail,&rom)) goto fin;
        if (rom&1) {r->etape=11; goto fin;}
        r->etape=12; r->detail=0x20;
        if (f->header && !nova_fenetres_pont(io,l)) goto fin;
        if (!nova_barres(r,io,f->header,l)) goto fin;
    }
    r->etape=18;
    enum nova_pi pi=nova_ressources_pi(&carte,l,r->pcie,&r->ecam_reserve);
    if (pi==NOVA_PI_INVALIDE) goto fin;
    r->pi=pi==NOVA_PI_COMPLET;
    r->etape=0; r->detail=0; r->segment=0; r->bus=0; r->devfn=0; r->statut=0;
    r->n_pci=l->pci; r->n_mmio=l->mmio; r->n_exclus=l->interdits;
fin:
    r->cause=l->cause;
    if (l->plein) r->etape=19;
    if (racines) gBS->FreePool(racines);
    if (carte.p) gBS->FreePool(carte.p);
}
