// SPDX-License-Identifier: MIT
// Annexe de provenance avant EBS, pour lectures CPU. La table DXE (PI 1.8)
// et les descripteurs du pont sont consultés sans allocation de ressource PCI.
struct nova_extent { uint64_t base, longueur; };
struct nova_liste {
    uint8_t *sortie;
    size_t capacite, pci, mmio, interdits;
};
static uint64_t nova_u64(const void *p) { uint64_t v; memcpy(&v,p,8); return v; }
static bool nova_extent_add(struct nova_liste *l, uint64_t base, uint64_t len, bool pci) {
    if (!len || base > UINT64_MAX-len || l->pci+l->mmio+l->interdits >= l->capacite) return false;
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
            (d.Type==EfiBootServicesData || d.Type==EfiRuntimeServicesData ||
             d.Type==EfiACPIReclaimMemory || d.Type==EfiACPIMemoryNVS ||
             d.Type==EfiBootServicesCode || d.Type==EfiRuntimeServicesCode);
        if (n || !type || (d.Attribute & EFI_MEMORY_RP) ||
            (code && (d.Attribute & EFI_MEMORY_XP))) return 0;
        n=fin-p;
    }
    return n;
}
// QWORD Address Space Descriptor, en vue CPU. Refuser les traductions PCI
// non identitaires jusqu'à leur qualification, même si le firmware les décrit.
static bool nova_fenetres(const uint8_t *p, size_t n, struct nova_liste *l, bool racine) {
    bool bus=false, mem=false;
    while (n>=2 && p[0]!=0x79) {
        if (n<46 || p[0]!=0x8a || p[1]!=43 || p[2] || p[3]>2) return false;
        uint64_t bas=nova_u64(p+14), haut=nova_u64(p+22), longueur=nova_u64(p+38);
        if (!longueur || longueur>UINT64_MAX-bas || nova_u64(p+30)) return false;
        // Configuration donne une dernière adresse; GetBarAttributes fournit
        // le masque d'alignement dans ce même champ (UEFI PCI I/O).
        if (racine && (haut<bas || haut-bas!=longueur-1)) return false;
        if (!racine && (p[3]!=0 || (haut & (haut+1)) || (bas & haut))) return false;
        if (p[3]==0) {
            if (!nova_extent_add(l,bas,longueur,true)) return false;
            mem=true;
        }
        if (p[3]==2) { if (haut>255) return false; bus=true; }
        p+=46; n-=46;
    }
    return n>=2 && p[0]==0x79 && (racine ? bus : mem);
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
            if (k>=l->capacite) {ok=false; break;}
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

// Registres du pont hôte, dans sa configuration conventionnelle. Le noyau
// confronte PCIEXBAR à MCFG et relit ces valeurs sur le bus avant usage.
static bool nova_ponts_decode(EFI_PCI_IO_PROTOCOL *io, uint64_t *config, uint64_t *mch, bool lire_mch) {
    UINT32 vals[4]={0}, copie[4]={0};
    unsigned offsets[]={0x60,0x64,0x48,0x4c};
    for (unsigned passe=0;passe<2;passe++)
        for (unsigned i=0;i<(lire_mch ? 4u : 2u);i++)
            if (!nova_cfg32(io,offsets[i],passe ? &copie[i] : &vals[i])) return false;
    if (memcmp(vals,copie,sizeof(vals))) return false;
    *config=((uint64_t)vals[1]<<32)|vals[0];
    *mch=((uint64_t)vals[3]<<32)|vals[2];
    return true;
}

static void nova_ressources(struct nova_a8_rapport *r, UINTN notes, EFI_HANDLE *enfants) {
    size_t premier=r->nombre+notes;
    if (premier>=251) return;
    uint8_t *dir=(uint8_t *)&r->pci[premier];
    struct nova_liste l={.sortie=dir+16,.capacite=250-premier};
    struct nova_carte carte={0};
    EFI_GUID guid=EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL_GUID, pci=EFI_PCI_IO_PROTOCOL_GUID;
    EFI_HANDLE *racines=NULL; UINTN n=0;
    if (!nova_carte_efi(&carte) || gBS->LocateHandleBuffer(ByProtocol,&guid,NULL,&n,&racines) ||
        !racines || !n) goto fin;
    for (UINTN i=0;i<n;i++) {
        EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL *root=NULL; void *p=NULL;
        if (gBS->HandleProtocol(racines[i],&guid,(void **)&root) || !root ||
            !root->Configuration || root->Configuration(root,&p) ||
            !nova_fenetres(p,nova_disponible(&carte,p,false),&l,true)) goto fin;
    }
    // Inventaire également les BAR mémoire assignées. GetBarAttributes fournit
    // la géométrie connue du firmware sans cycle de sizing effectué par NovaOS.
    uint64_t pcie=0, mch=0;
    for (UINTN i=0;i<r->nombre;i++) {
        EFI_PCI_IO_PROTOCOL *io=NULL;
        unsigned entete=r->pci[i].header;
        if (entete>1 || gBS->HandleProtocol(enfants[i],&pci,(void **)&io) || !io) goto fin;
        const struct nova_a8_pci *f=&r->pci[i];
        uint32_t rom;
        // Une ROM active n'a pas de taille démontrée par GetBarAttributes.
        if (!nova_cfg32(io,entete ? 0x38 : 0x30,&rom) || (rom&1) ||
            (entete && !nova_fenetres_pont(io,&l))) goto fin;
        if (!f->segment && !f->bus && !f->devfn && (f->classe>>8)==0x060000 &&
            (f->ident==0x29c08086 || f->ident==0x19108086 || f->ident==0x9a148086))
            nova_ponts_decode(io,&pcie,&mch,f->ident!=0x29c08086);
        unsigned barres=entete==0 ? 6 : 2;
        for (unsigned j=0;j<barres;j++) {
            UINT32 lo,hi=0;
            if (io->Pci.Read(io,EfiPciIoWidthUint32,16+4*j,1,&lo) || lo==UINT32_MAX) goto fin;
            if (lo&1) continue;
            unsigned type=(lo>>1)&3, index=j;
            if (type==3) goto fin;
            if (type==2 && (++j>=barres || io->Pci.Read(io,EfiPciIoWidthUint32,16+4*j,1,&hi))) goto fin;
            uint64_t base=((uint64_t)hi<<32)|(lo&~15u);
            if (!base) continue;
            void *p=NULL;
            if (!io->GetBarAttributes || io->GetBarAttributes(io,index,NULL,&p) || !p) goto fin;
            size_t avant=l.pci;
            bool ok=nova_fenetres(p,nova_disponible(&carte,p,false),&l,false) &&
                avant+1==l.pci && nova_u64(l.sortie+16*avant)==base;
            gBS->FreePool(p);
            if (!ok) goto fin;
        }
    }
    dir[8]=l.pci;
    enum nova_pi pi=nova_ressources_pi(&carte,&l,pcie,&dir[13]);
    if (pi==NOVA_PI_INVALIDE) goto fin;
    dir[9]=l.mmio;
    dir[10]=pi==NOVA_PI_COMPLET;
    dir[12]=l.interdits;
    size_t k=(size_t)dir[8]+dir[9]+dir[12];
    if (pcie && k<l.capacite) {
        struct nova_extent decode={pcie,mch};
        memcpy(l.sortie+16*k,&decode,16);
        dir[11]=1;
    }
    memcpy(dir,"NVMMIO01",8);
fin:
    if (racines) gBS->FreePool(racines);
    if (carte.p) gBS->FreePool(carte.p);
}
