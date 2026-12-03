// SPDX-License-Identifier: MIT
// Les intervalles sont demi-ouverts. Aucun descripteur PCI n'accorde de MMIO.
enum nova_role { NOVA_ALLOCATION, NOVA_ATTRIBUEE, NOVA_RESERVEE, NOVA_CONSOMMEE,
    NOVA_PRODUITE, NOVA_NON_ATTRIBUEE, NOVA_INDETERMINEE, NOVA_CONTRADICTOIRE,
    NOVA_FENETRE_VIDE };
enum nova_source { NOVA_CONFIGURATION, NOVA_BAR, NOVA_CRS, NOVA_PRS, NOVA_PONT, NOVA_SPI_FIXE };
struct nova_ressource {
    enum nova_role role;
    enum nova_source source;
    uint8_t espace, flags, attributs;
    uint64_t hote, pci, longueur, translation, granularite;
};
static uint64_t nova_entier(const uint8_t *p, unsigned largeur) {
    uint64_t v=0;
    for (unsigned i=0;i<largeur;i++) v|=(uint64_t)p[i]<<(8*i);
    return v;
}
static bool nova_intervalle(uint64_t bas,uint64_t taille) {
    return taille && taille<=UINT64_MAX-bas;
}
// Décalage de bus signé en complément à deux, sans wrap ni conversion signée.
static bool nova_decaler(uint64_t a,uint64_t offset,uint64_t *b) {
    if (offset>>63) {
        uint64_t delta=~offset+1;
        if (delta>a) return false;
        *b=a-delta;
    } else {
        if (offset>UINT64_MAX-a) return false;
        *b=a+offset;
    }
    return true;
}
static bool nova_etendue(uint64_t min,uint64_t max,uint64_t *nombre) {
    if (max<min || max==UINT64_MAX) return false;
    *nombre=max-min+1;
    return true;
}
// _MIN et _MAX des anciens Memory Range sont deux BASES possibles.
static unsigned nova_memoire_acpi(const uint8_t *p,size_t charge,struct nova_ressource *r) {
    unsigned w=p[0]==0x81 ? 2 : 4;
    bool fixe=p[0]==0x86;
    if (charge!=1+(fixe?2:4)*w || (p[3]&~1u)) return 3;
    uint64_t unite=w==2 ? 256 : 1;
    uint64_t min=nova_entier(p+4,w)*unite;
    uint64_t max=fixe ? min : nova_entier(p+4+w,w)*unite;
    uint64_t taille=nova_entier(p+4+(fixe?1:3)*w,w)*unite;
    if (max<min || !nova_intervalle(max,taille) || max+taille>(1ull<<(w==2 ? 24 : 32))) return 5;
    r->role=min==max && r->source!=NOVA_PRS ? NOVA_CONSOMMEE : NOVA_ALLOCATION;
    r->granularite=fixe ? 0 : nova_entier(p+4+2*w,w);
    if (w==2 && !r->granularite) r->granularite=65536;
    r->attributs=p[3]; r->hote=r->pci=min; r->longueur=max-min+taille;
    return 0;
}
static unsigned nova_normaliser(const uint8_t *p,size_t n,enum nova_source source,
                                 struct nova_ressource *r,size_t *pas) {
    *r=(struct nova_ressource){.source=source,.role=NOVA_CONTRADICTOIRE};
    if (!p || n<3) return 1;
    size_t charge=nova_entier(p+1,2);
    if (charge>n-3) return 1;
    *pas=3+charge;
    if (source!=NOVA_BAR && (p[0]==0x81 || p[0]==0x85 || p[0]==0x86))
        return nova_memoire_acpi(p,charge,r);
    bool ext=p[0]==0x8b;
    unsigned w=p[0]==0x88 ? 2 : p[0]==0x87 ? 4 : p[0]==0x8a || ext ? 8 : 0;
    if (!w || (source==NOVA_BAR && p[0]!=0x8a)) {
        r->role=NOVA_INDETERMINEE; return 2;
    }
    if (charge!=(ext ? 53u : 3+5*w) || p[3]>2) return 3;
    r->espace=p[3]; r->flags=p[4]; r->attributs=p[5];
    // Décodage soustractif, translation sparse/type ou source externe : la portée
    // CPU ne peut être circonscrite par ce descripteur.
    if ((r->flags&0xf2) || (p[3]==0 && (p[5]&0xe0)) ||
        (p[3]==1 && (p[5]&0xf0)) || (p[3]==2 && p[5])) return 4;
    if (ext && (p[6]!=1 || p[7] || nova_entier(p+48,8))) return 4;
    const uint8_t *champs=p+(ext?8:6);
    r->granularite=nova_entier(champs,w);
    uint64_t min=nova_entier(champs+w,w), max=nova_entier(champs+2*w,w);
    uint64_t tr=nova_entier(champs+3*w,w), len=nova_entier(champs+4*w,w);
    bool acpi=source==NOVA_CRS || source==NOVA_PRS;
    bool uefi=!acpi && p[0]==0x8a;
    uint64_t g=r->granularite;
    if (!uefi && (g==UINT64_MAX || (g&(g+1)))) return 6;
    if (uefi && r->espace==0 && g && g!=32 && g!=64) return 6;
    r->hote=min; r->pci=min;
    // Configuration() peut énumérer une classe de fenêtre sans aucun espace.
    // Aucun octet, aucune traduction et aucun propriétaire ne sont publiés.
    if (source==NOVA_CONFIGURATION && p[0]==0x8a && !r->espace && !r->flags &&
        (r->attributs==0 || r->attributs==6) && (g==32 || g==64) &&
        !min && !max && !tr && !len) {
        r->role=NOVA_FENETRE_VIDE;
        return 0;
    }
    if (tr) {
        if (r->espace!=0) return 4;
        if (uefi) {
            if (!nova_decaler(min,tr,&r->pci)) return 4;
            r->translation=tr;
        } else if (acpi && ext && !(r->flags&1)) {
            // ACPI producer: adresse primaire = adresse secondaire + _TRA.
            if (!nova_decaler(min,tr,&r->hote)) return 4;
            r->translation=0-tr;
        } else return 4;
    }
    if (source==NOVA_BAR) {
        if (r->espace!=0 || !nova_intervalle(min,len) || !nova_intervalle(r->pci,len)) return 5;
        if (r->granularite && r->granularite!=32 && r->granularite!=64) return 6;
        bool fin=max==min+len-1;
        // EDK II PciIoGetBarAttributes fournit PciBar.Alignment. La vérification
        // indépendante de type, adresse PCI et alignement naturel suit ce décodage.
        bool masque=max!=UINT64_MAX && !(max&(max+1)) && !(r->pci&max);
        if (!fin && !masque) return 6;
        r->role=r->pci ? NOVA_ATTRIBUEE : NOVA_NON_ATTRIBUEE;
        r->longueur=len;
        return 0;
    }
    uint64_t enveloppe;
    if (!nova_etendue(min,max,&enveloppe) || len>enveloppe ||
        !nova_intervalle(r->pci,enveloppe) || !nova_intervalle(r->hote,enveloppe)) return 5;
    if (acpi) {
        unsigned fixes=r->flags&12;
        if ((r->espace==2 && max>255) || (r->espace==1 && max>65535)) return 5;
        if (len && fixes==12) {
            if (g || len!=enveloppe) return 5;
        } else if (source==NOVA_PRS) {
            if (fixes==12 || (len && (fixes || (len&g))) ||
                ((fixes&4) && (min&g)) || ((fixes&8) && ((max&g)!=g)) ||
                min>UINT64_MAX-g) return 5;
            uint64_t premier=(min+g)&~g;
            uint64_t necessaire=len ? len : g+1;
            if (necessaire>enveloppe || premier>max-(necessaire-1)) return 5;
        } else return 5;
        // Même des bornes fixes dans _PRS décrivent une possibilité.
        if (source==NOVA_PRS) {
            r->role=NOVA_ALLOCATION; r->longueur=enveloppe;
            return 0;
        }
    }
    if (r->espace==2 && (max>255 || !len || len!=enveloppe)) return 5;
    if (r->espace==1 && max>65535) return 5;
    // La totalité de l'enveloppe reste exclue, même si le placement est variable
    // et que le propriétaire de la ressource mémoire reste indéterminé.
    if (!len || (len!=enveloppe && (r->flags&12)==12)) {
        r->role=NOVA_CONTRADICTOIRE;
        return 5;
    }
    else if (len!=enveloppe) r->role=uefi ? NOVA_INDETERMINEE : NOVA_ALLOCATION;
    else if (ext && (r->flags&1)) r->role=NOVA_CONSOMMEE;
    else if (!uefi && !ext && source==NOVA_CONFIGURATION && r->espace==0)
        r->role=NOVA_INDETERMINEE; // intervalle connu, propriétaire non attesté
    else if (source==NOVA_CRS && ext) r->role=NOVA_PRODUITE;
    else r->role=source==NOVA_CRS ? NOVA_RESERVEE : NOVA_PRODUITE;
    r->longueur=enveloppe;
    return 0;
}
