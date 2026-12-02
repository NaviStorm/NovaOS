// SPDX-License-Identifier: MIT
// Consultations EFI avant EBS. Aucun appel de configuration, de réservation ou de transfert.
extern EFI_HANDLE nova_usb_parent(uint64_t, uint64_t);
extern void nova_usb_etape(unsigned);
extern void nova_usb_producteur(uint64_t, uint64_t);
extern bool nova_usb_attend_pairs(void);
static bool nova_fenetre_pref64(EFI_PCI_IO_PROTOCOL *,uint32_t,uint32_t *,uint32_t *);
extern void nova_usb_garder_pairs(uint32_t *, size_t);
extern void nova_usb_gcd(uint64_t,uint64_t,uint64_t,uint64_t,uint32_t,void *,void *);
extern void nova_usb_bar_validee(EFI_PCI_IO_PROTOCOL *,uint64_t,uint64_t,uint64_t,void *);

static bool nova_usb_code_image(const struct nova_carte *carte, const EFI_LOADED_IMAGE_PROTOCOL *img,
                                const void *fonction) {
    uintptr_t base=(uintptr_t)img->ImageBase, p=(uintptr_t)fonction;
    return base && img->ImageSize && img->ImageSize<=UINT64_MAX-base &&
        p>=base && p-base<img->ImageSize && nova_disponible(carte,fonction,true);
}

static void nova_usb_identifier_producteur(const struct nova_carte *carte, const struct nova_liste *l,
                                          const struct nova_gcd *e) {
    EFI_HANDLE parent=nova_usb_parent(e->base,e->taille);
    if (!parent || !e->image || e->appareil || e->type!=3 ||
        !(e->capacites&1) || (e->attributs&0x800000000000201eull)) return;
    nova_usb_etape(1);
    unsigned producteurs=0;
    for (size_t i=0;i<l->racines_fin;i++) {
        const struct nova_entree *x=&l->entrees[i];
        if (x->r.espace || x->r.hote>=e->base+e->taille || e->base>=x->r.hote+x->r.longueur) continue;
        if (x->titulaire.racine!=parent || x->titulaire.segment || x->r.source!=NOVA_CONFIGURATION ||
            x->r.role!=NOVA_PRODUITE || x->r.translation || x->r.hote>e->base ||
            e->base+e->taille>x->r.hote+x->r.longueur) return;
        producteurs++;
    }
    if (producteurs!=1) return;
    nova_usb_etape(2);
    EFI_GUID charge=EFI_LOADED_IMAGE_PROTOCOL_GUID, pont=EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL_GUID;
    EFI_GUID allocation={0xcf8034be,0x6768,0x4d8b,{0xb7,0x39,0x7c,0xce,0x68,0x3a,0x9f,0xbe}};
    EFI_LOADED_IMAGE_PROTOCOL *img=NULL;
    EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL *root=NULL;
    void **allocateur=NULL;
    if (gBS->HandleProtocol(e->image,&charge,(void **)&img) ||
        nova_disponible(carte,img,false)<sizeof(*img) || img->Revision!=EFI_LOADED_IMAGE_PROTOCOL_REVISION ||
        img->ImageCodeType!=EfiBootServicesCode) return;
    nova_usb_etape(3);
    if (
        gBS->HandleProtocol(parent,&pont,(void **)&root) || nova_disponible(carte,root,false)<sizeof(*root) ||
        root->SegmentNumber || !root->ParentHandle) return;
    nova_usb_etape(4);
    if (
        gBS->HandleProtocol(root->ParentHandle,&allocation,(void **)&allocateur) ||
        nova_disponible(carte,allocateur,false)<4*sizeof(void *)) return;
    nova_usb_etape(5);
    // GetNextRootBridge/GetAllocAttributes/StartBusEnumeration et NotifyPhase sont de la même image.
    for (unsigned i=0;i<4;i++) if (!nova_usb_code_image(carte,img,allocateur[i])) return;
    nova_usb_etape(6);
    if (!nova_usb_code_image(carte,img,(void *)root->Configuration) ||
        !nova_usb_code_image(carte,img,(void *)root->Pci.Read) ||
        !nova_usb_code_image(carte,img,(void *)root->Mem.Read)) return;
    nova_usb_etape(7);
    nova_usb_producteur(e->base,e->taille);
}

static void nova_usb_photographier_bus(const struct nova_a8_rapport *r, EFI_HANDLE *enfants) {
    // Pour une cible sur le bus racine, tout accès CPU aux enfants d'un pont
    // à décodage positif doit traverser une de ses fenêtres. Le noyau les relit.
    if (!nova_usb_attend_pairs() || r->etape || (r->detail&5)) return;
    size_t n=0, suivant=0;
    for (size_t i=0;i<r->nombre;i++) {
        if (r->pci[i].segment) return;
        if (!r->pci[i].bus) n++;
    }
    if (!n || n>256) return;
    uint32_t *lignes=NULL;
    if (gBS->AllocatePool(EfiLoaderData,n*14*sizeof(*lignes),(void **)&lignes)) return;
    EFI_GUID pci=EFI_PCI_IO_PROTOCOL_GUID;
    for (size_t i=0;i<r->nombre;i++) {
        const struct nova_a8_pci *f=&r->pci[i];
        if (f->bus) continue;
        EFI_PCI_IO_PROTOCOL *io=NULL;
        uint32_t *p=lignes+14*suivant++, header, cmd;
        if (f->header>1 || gBS->HandleProtocol(enfants[i],&pci,(void **)&io) ||
            !io || !nova_cfg32(io,0,p+1) || p[1]!=f->ident || !nova_cfg32(io,8,p+2) || p[2]!=f->classe ||
            !nova_cfg32(io,12,&header) || ((header>>16)&127)!=f->header || !nova_cfg32(io,4,&cmd)) goto refus;
        p[0]=f->devfn; p[3]=(header>>16)&255; p[4]=cmd&2;
        p[12]=0; p[13]=0;
        if (!f->header) {
            for (unsigned j=0;j<6;j++) if (!nova_cfg32(io,16+4*j,p+5+j)) goto refus;
        } else {
            const unsigned offsets[]={0x10,0x14,0x18,0x20,0x24,0x3c};
            if ((f->classe>>8)!=0x060400) goto refus;
            for (unsigned j=0;j<6;j++) if (!nova_cfg32(io,offsets[j],p+5+j)) goto refus;
            p[7]&=0xffffff; p[10]>>=16;
            if ((p[9]&15)==1 && !nova_fenetre_pref64(io,p[9],p+12,p+13)) goto refus;
        }
        if (!nova_cfg32(io,f->header ? 0x38 : 0x30,p+11) || (p[11]&1)) goto refus;
    }
    nova_usb_garder_pairs(lignes,n);
    return;
refus:
    gBS->FreePool(lignes);
}
