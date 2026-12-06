// SPDX-License-Identifier: MIT
// Annexe de provenance avant EBS, pour lectures CPU. La table DXE (PI 1.8)
// et les descripteurs du pont sont consultés sans allocation de ressource PCI.
#include "nova_normalisation_pci.h"

struct nova_proprietaire {
    EFI_HANDLE racine;
    uint16_t segment;
    uint8_t bus, devfn, secondaire, dernier;
};
struct nova_entree { struct nova_ressource r; struct nova_proprietaire titulaire; uint16_t commande; uint8_t registre; };
// Provenance des exclusions, sans pointeur firmware. Aucune entrée ne donne
// le droit de lire le périphérique. L'identité et les bases seront relues.
struct nova_origine_pci {
    uint64_t cpu, bus, longueur;
    uint16_t segment;
    uint8_t numero, devfn, source, role, registre, reserve;
};
_Static_assert(sizeof(struct nova_origine_pci)==32,"origine PCI");
struct nova_extent { uint64_t base, longueur; };
// Annexe de diagnostic en échec seulement. Aucun handle, aucune autorité.
struct nova_erreur_brute { uint64_t magic, a, b, c; };
#define NOVA_ERREUR_BRUTE 0x313052524544564eull /* NVDERR01 */
// Diagnostic de la fenêtre mémoire de la racine la plus proche du BAR, avec
// le nombre de fenêtres examinées et de couvertures productrices complètes.
struct nova_route_photo { uint64_t pci,hote,longueur,fenetres,productrices; };
// Faits PI sérialisables, sans exposer les handles du firmware.
struct nova_fait_pi {
    uint64_t base, taille, capacites, attributs;
    uint32_t type, titulaire;
};
_Static_assert(sizeof(struct nova_fait_pi)==40,"fait PI");
struct nova_liste {
    struct nova_fait_pi *faits_pi;
    EFI_HANDLE racine_unique;
    struct nova_route_photo route;
    struct {uint64_t magic,cap,ep,dmi;} pont_efi;
    EFI_HANDLE appareil;
    unsigned allocation_spi;
    struct nova_erreur_brute erreur;
    uint64_t table_dxe, entree_locale, motif_local;
    bool deux_codes_donnees;
    uint8_t *sortie;
    size_t capacite, limite, pci, mmio, interdits;
    bool plein;
    uint8_t cause;
    struct nova_entree *entrees;
    size_t nombre, places, racines_fin, fonctions_finies;
    struct nova_proprietaire titulaire;
    const struct nova_a8_pci *fonctions;
    size_t n_fonctions;
    uint16_t constats;
    struct nova_ressource derniere;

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
        if (!d.NumberOfPages || (d.PhysicalStart&4095) || d.NumberOfPages>(UINT64_MAX-d.PhysicalStart)/4096) return 0;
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
// Le journal typé reste privé au chargeur. Seules les exclusions CPU sont
// exportées. Une collision ne peut jamais fournir un droit de lecture.
static bool nova_parent(const struct nova_liste *l,const struct nova_entree *p,const struct nova_entree *e) {
    const struct nova_proprietaire *a=&p->titulaire,*b=&e->titulaire;
    if (p->r.role!=NOVA_PRODUITE || p->r.source==NOVA_BAR ||
        !a->racine || a->racine!=b->racine || a->segment!=b->segment ||
        e->r.source==NOVA_CONFIGURATION || p->r.translation!=e->r.translation ||
        p->r.hote>e->r.hote || p->r.hote+p->r.longueur<e->r.hote+e->r.longueur) return false;
    if (p->r.source==NOVA_CONFIGURATION) return true;
    unsigned bus=b->bus, dernier=e->r.source==NOVA_PONT ? b->dernier : bus;
    // Un ancêtre doit être atteint par une chaîne unique de bus secondaires.
    // Les numéros de bus décroissent strictement à chaque remontée.
    while (bus>a->bus) {
        const struct nova_a8_pci *pont=NULL;
        for (size_t i=0;i<l->n_fonctions;i++) {
            const struct nova_a8_pci *f=&l->fonctions[i];
            if (f->segment!=a->segment || f->header!=1 || f->secondaire!=bus) continue;
            if (pont || f->primaire!=f->bus || f->bus>=bus || dernier>f->dernier) return false;
            pont=f;
        }
        if (!pont) return false;
        if (pont->bus==a->bus) return pont->devfn==a->devfn;
        bus=pont->bus;
    }
    return false;
}
static bool nova_inscrire(struct nova_liste *l,struct nova_ressource r) {
    if (r.role==NOVA_FENETRE_VIDE) return true;
    l->derniere=r;
    struct nova_entree e={.r=r,.titulaire=l->titulaire};
    if (r.role==NOVA_INDETERMINEE || r.role==NOVA_ALLOCATION) l->constats|=1;
    if (r.espace==1) return true;
    if (l->nombre==l->places) {
        size_t max=NOVA_BUDGET_REMIS/sizeof(e);
        size_t n=l->places ? 2*l->places : 16;
        if (n>max) n=max;
        void *tmp=NULL;
        if (n<=l->nombre || gBS->AllocatePool(EfiLoaderData,n*sizeof(e),&tmp)) {
            l->plein=true; return false;
        }
        if (l->entrees) {
            memcpy(tmp,l->entrees,l->nombre*sizeof(e));
            gBS->FreePool(l->entrees);
        }
        l->entrees=tmp; l->places=n;
    }
    if (!r.espace) {
        for (size_t i=0;i<l->nombre && (l->constats&6)!=6;i++) {
            const struct nova_entree *a=&l->entrees[i];
            if (a->r.espace || a->r.hote>=r.hote+r.longueur ||
                r.hote>=a->r.hote+a->r.longueur) continue;
            if (nova_parent(l,a,&e) || nova_parent(l,&e,a)) l->constats|=2;
            else l->constats|=4;
        }
        if (!nova_extent_add(l,r.hote,r.longueur,true)) return false;
    }
    l->entrees[l->nombre++]=e;
    return true;
}
static bool nova_fenetres(const uint8_t *p,size_t n,struct nova_liste *l,bool racine) {
    bool bus=false,mem=false;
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
        size_t pas=0;
        struct nova_ressource r;
        l->cause=nova_normaliser(p,n,racine ? NOVA_CONFIGURATION : NOVA_BAR,&r,&pas);
        if (l->cause || !nova_inscrire(l,r)) return false;
        bus|=r.espace==2; mem|=r.espace==0;
        p+=pas; n-=pas;
    }
}

// Ramène un intervalle de registre PCI dans l'espace CPU. Une fenêtre racine
// traduite exige une correspondance unique pour toute la plage du périphérique.
static bool nova_route_hote(const struct nova_liste *l,uint64_t pci,uint64_t len,
                            uint64_t *hote,uint64_t *offset) {
    if (!nova_intervalle(pci,len)) return false;
    bool vu=false, traduite=false;
    for (size_t i=0;i<l->racines_fin;i++) {
        const struct nova_entree *e=&l->entrees[i];
        const struct nova_ressource *r=&e->r;
        if (e->titulaire.racine!=l->titulaire.racine || r->espace) continue;
        if (!nova_intervalle(r->pci,r->longueur) || !nova_intervalle(r->hote,r->longueur)) return false;
        traduite|=r->translation!=0;
        if (r->pci>=pci+len || pci>=r->pci+r->longueur) continue;
        if (pci<r->pci || pci+len>r->pci+r->longueur ||
            (vu && *offset!=r->translation)) return false;
        *offset=r->translation; *hote=r->hote+(pci-r->pci); vu=true;
    }
    if (vu) return true;
    *hote=pci; *offset=0;
    return !traduite;
}

static void nova_refus_brut(const uint8_t *,size_t,bool,unsigned);
static bool nova_decrire(const void *p, struct nova_liste *l, bool racine, bool *bar_nulle) {
    struct nova_carte actuelle={0};
    l->cause=7;
    bool ok=false;
    if (nova_carte_efi(&actuelle)) {
        size_t n=nova_disponible(&actuelle,p,false);
        if (n>NOVA_BUDGET_REMIS) n=NOVA_BUDGET_REMIS;
        const uint8_t *octets=p;
        if (!racine && bar_nulle && n>=2 && octets[0]==0x79 &&
            (octets[1]==0 || octets[1]==0x87)) {
            // End Tag en première position, checksum omis ou correct.
            *bar_nulle=true;
            l->cause=0;
            ok=true;
        } else if (n) ok=nova_fenetres(p,n,l,racine);
        if (!ok) {
            if (!racine && l->erreur.magic && n>=2) {
                // Seulement le type et son octet de longueur/checksum.
                l->erreur.c=(1ull<<16)|nova_entier(octets,2);
            }
            nova_refus_brut(p,n,racine,l->cause);
        }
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
typedef EFI_STATUS (EFIAPI *nova_get_descriptor)(uint64_t,struct nova_gcd *);
// La largeur du processeur est une borne supérieure. Un firmware décrivant
// moins d'espace ne fournit pas la preuve de couverture de ce repli.
static uint64_t nova_limite_physique(void) {
#if defined(__x86_64__)
    unsigned a,b,c,d;
    __asm__ volatile ("cpuid" : "=a"(a),"=b"(b),"=c"(c),"=d"(d) : "0"(0x80000000u),"2"(0));
    if (a<0x80000008u) return 0;
    __asm__ volatile ("cpuid" : "=a"(a),"=b"(b),"=c"(c),"=d"(d) : "0"(0x80000008u),"2"(0));
    unsigned bits=a&255;
    return bits>=32 && bits<=63 ? 1ull<<bits : 0;
#else
    return 0;
#endif
}
// Deux parcours complets, monotones et identiques, sans suivre les handles.
// Un trou ou un statut d'échec conserve le refus global.
static bool nova_carte_par_adresse(nova_get_descriptor get,uint64_t fin,
                                   struct nova_gcd **sortie,UINTN *nombre) {
    if (!fin) return false;
    UINTN n=0,cap=0;
    struct nova_gcd *table=NULL;
    for (unsigned tour=0;tour<2;tour++) {
        UINTN i=0;
        for (uint64_t base=0;base<fin;i++) {
            struct nova_gcd e={0};
            if (get(base,&e) || e.base!=base || !e.taille || e.taille>fin-base || e.type>6) goto echec;
            e.pad=0;
            if (tour==0) {
                if (i==cap) {
                    UINTN max=NOVA_BUDGET_REMIS/sizeof(e);
                    UINTN suivant=cap ? cap*2 : 16;
                    if (suivant>max) suivant=max;
                    struct nova_gcd *p=NULL;
                    if (suivant<=cap || gBS->AllocatePool(EfiLoaderData,suivant*sizeof(e),(void **)&p)) goto echec;
                    if (table) {memcpy(p,table,i*sizeof(e)); gBS->FreePool(table);}
                    table=p; cap=suivant;
                }
                table[i]=e;
            } else if (i>=n || memcmp(&table[i],&e,sizeof e)) goto echec;
            base+=e.taille;
        }
        if (tour && i!=n) goto echec;
        n=i;
    }
    *sortie=table; *nombre=n;
    return true;
echec:
    if (table) gBS->FreePool(table);
    return false;
}
enum nova_pi { NOVA_PI_ABSENT, NOVA_PI_INVALIDE, NOVA_PI_COMPLET };
static bool nova_code_image(const struct nova_carte *carte, const EFI_LOADED_IMAGE_PROTOCOL *img,
                                const void *fonction) {
    uintptr_t base=(uintptr_t)img->ImageBase, p=(uintptr_t)fonction;
    return base && img->ImageSize && img->ImageSize<=UINT64_MAX-base &&
        p>=base && p-base<img->ImageSize && nova_disponible(carte,fonction,true);
}

#ifdef NOVA_OBSERVER_XHCI
#include "nova_gcd_usb.h"
#endif
static bool nova_mmio_pi_libre(const struct nova_gcd *e) {
    const uint64_t incompatibles = EFI_MEMORY_RUNTIME | EFI_MEMORY_RP | 0x1e;
    return e->type == 3 && !e->appareil && !e->image && (e->capacites & 1) &&
        !(e->attributs & incompatibles) && !(e->base & 4095) && !(e->taille & 4095);
}
// Diagnostic du contrôle 3. Ne déréférence jamais la cible. Un motif est
// publié même lorsque le descripteur fautif ne contient pas la cible.
static bool nova_code_dxe(const struct nova_carte *m,uint64_t cible,
                          struct nova_liste *l,struct nova_a8_rapport *r) {
    unsigned motif=cible ? 2 : 1, couvert=0;
    uint32_t type=UINT32_MAX;
    uint64_t attributs=0;
    for (UINTN i=0;cible && i<m->n;i+=m->pas) {
        EFI_MEMORY_DESCRIPTOR d;
        memcpy(&d,m->p+i,sizeof d);
        if (!d.NumberOfPages || (d.PhysicalStart&4095) ||
            d.NumberOfPages>(UINT64_MAX-d.PhysicalStart)/4096) {
            type=d.Type; attributs=d.Attribute; motif=3; break;
        }
        if (cible<d.PhysicalStart || (cible-d.PhysicalStart)/4096>=d.NumberOfPages) continue;
        type=d.Type; attributs=d.Attribute;
        if (++couvert>1) {motif=4; break;}
        if (type!=EfiBootServicesCode && type!=EfiRuntimeServicesCode) motif=5;
        else if (attributs&EFI_MEMORY_RP) motif=6;
        else if (attributs&EFI_MEMORY_XP) motif=7;
        else motif=0;
    }
    if (!motif) return true;
    l->erreur=(struct nova_erreur_brute){NOVA_ERREUR_BRUTE,cible,type,attributs};
    l->cause=16+motif;
    r->statut=0; // Aucun appel GetMemorySpaceMap.
    return false;
}
// UEFI 2.10 §37.7.1. Seule la première méthode du protocole est consultée.
// Aucun saut vers les adresses DXE rejetées. Les permissions relevées ne
// changent jamais la décision d'admission du code.
struct nova_attr;
typedef EFI_STATUS (EFIAPI *nova_get_attr)(struct nova_attr *,uint64_t,uint64_t,uint64_t *);
struct nova_attr { nova_get_attr lire; };
static unsigned nova_protection_page(struct nova_attr *p,nova_get_attr lire,uint64_t adresse) {
    const uint64_t ro=1ull<<17, masque=ro|EFI_MEMORY_RP|EFI_MEMORY_XP;
    uint64_t a=0,b=0,base=adresse&~4095ull;
    if (!adresse || !nova_intervalle(base,4096) ||
        lire(p,base,4096,&a) || lire(p,base,4096,&b) || a!=b || (a&~masque)) return 0;
    return 8u | ((a & EFI_MEMORY_RP) ? 4u : 0u) | ((a & EFI_MEMORY_XP) ? 2u : 0u) | !!(a&ro);
}
static uint64_t nova_protections_dxe(uint64_t globale,uint64_t locale) {
    EFI_GUID guid={0xf4560cf6,0x40ec,0x4b4a,{0xa1,0x92,0xbf,0x1d,0x57,0xd0,0xb1,0x89}};
    struct nova_attr *p=NULL;
    if (!gBS->LocateProtocol || gBS->LocateProtocol(&guid,NULL,(void **)&p) || !p) return 0;
    struct nova_carte carte={0};
    uint64_t resultat=0;
    if (nova_carte_efi(&carte) && nova_disponible(&carte,p,false)>=sizeof(*p)) {
        nova_get_attr lire=p->lire;
        if ((uintptr_t)lire!=globale && (uintptr_t)lire!=locale && nova_disponible(&carte,(const void *)lire,true)) {
            unsigned g=nova_protection_page(p,lire,globale);
            unsigned l=(globale>>12)==(locale>>12) && locale ? g : nova_protection_page(p,lire,locale);
            resultat=((uint64_t)g<<8)|((uint64_t)l<<16);
        }
    }
    if (carte.p) gBS->FreePool(carte.p);
    return resultat;
}
static enum nova_pi nova_table_dxe(const struct nova_carte *m,struct nova_dxe **resultat) {
    EFI_GUID guid={0x05ad34ba,0x6f02,0x4214,{0x95,0x2e,0x4d,0xa0,0x39,0x8e,0x2b,0xb9}};
    *resultat=NULL;
    if (gST->NumberOfTableEntries>SIZE_MAX/sizeof(EFI_CONFIGURATION_TABLE) ||
        nova_disponible(m,gST->ConfigurationTable,false)<gST->NumberOfTableEntries*sizeof(EFI_CONFIGURATION_TABLE))
        return NOVA_PI_ABSENT;
    for (UINTN i=0;i<gST->NumberOfTableEntries;i++) {
        EFI_CONFIGURATION_TABLE *t=&gST->ConfigurationTable[i];
        if (!memcmp(&guid,&t->VendorGuid,sizeof guid)) {
            if (*resultat || !t->VendorTable) return NOVA_PI_INVALIDE;
            *resultat=t->VendorTable;
        }
    }
    return *resultat ? NOVA_PI_COMPLET : NOVA_PI_ABSENT;
}
// Un descripteur GCD nomme une allocation CPU. Il ne prouve pas le routage
// du BAR PCI ni l'absence d'alias. Ce constat est uniquement photographique.
static unsigned nova_allocation_spi(uint64_t base,EFI_HANDLE enfant) {
    if (!enfant) return 0;
    struct nova_carte m={0};
    struct nova_dxe *table=NULL;
    unsigned etat=0;
    if (nova_carte_efi(&m) && nova_table_dxe(&m,&table)==NOVA_PI_COMPLET &&
        nova_entete_pi(table,nova_disponible(&m,table,false))) {
        nova_get_descriptor local=(nova_get_descriptor)table->avant[4];
        if (nova_disponible(&m,(const void *)local,true)) {
            struct nova_gcd a={0},b={0};
            EFI_STATUS premiere=local(base,&a),seconde=local(base,&b);
            a.pad=b.pad=0;
            if (premiere!=seconde) etat=1;
            else if (premiere==EFI_NOT_FOUND) etat=2;
            else if (!premiere) {
                if (memcmp(&a,&b,sizeof a)) etat=1;
                else if (a.type!=3 || a.base!=base || a.taille!=4096) etat=3;
                else etat=(a.image && a.appareil==enfant) ? 4 : 5;
            }
        }
    }
    if (m.p) gBS->FreePool(m.p);
    return etat;
}
// La racine unique doit décrire le même chemin que le handle du System
// Agent. Ces lectures PCI conventionnelles ne consultent aucune table DMA.
// Le bit 16 décrit la route. Le bit 0 reste une image non identifiée.
static bool nova_route_ecam(EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL *root,
        const struct nova_liste *l, uint64_t pci, uint64_t mch, uint64_t longueur) {
    if (!root || root->SegmentNumber || !root->Pci.Read ||
        l->pont_efi.magic!=0x31304f524248564eull || !(mch&1)) return false;
    const struct nova_a8_pci *h=NULL;
    for (size_t i=0;i<l->n_fonctions;i++) {
        const struct nova_a8_pci *f=l->fonctions+i;
        if (f->segment) return false;
        if (!f->bus && !f->devfn) { if (h) return false; h=f; }
    }
    if (!h || (h->classe>>8)!=0x060000) return false;
    const uint8_t reg[]={0,8,0x60,0x64,0x48,0x4c,0x40,0x44,0x68,0x6c,0xe4,0xbc};
    const uint32_t attendu[]={h->ident,h->classe,(uint32_t)pci,pci>>32,(uint32_t)mch,mch>>32,
        (uint32_t)l->pont_efi.ep,l->pont_efi.ep>>32,(uint32_t)l->pont_efi.dmi,l->pont_efi.dmi>>32,
        (uint32_t)l->pont_efi.cap};
    uint32_t tolud=0;
    for (unsigned tour=0;tour<2;tour++) for (size_t i=0;i<sizeof reg;i++) {
        uint32_t v=0;
        if (root->Pci.Read(root,EfiPciIoWidthUint32,reg[i],1,&v)) return false;
        if (reg[i]!=0xbc) { if (v!=attendu[i]) return false; }
        else if (!tour) tolud=v;
        else if (v!=tolud) return false;
    }
    uint64_t base=pci&~7ull;
    if (!(tolud&0xfff00000u) || (tolud&0xffffe) || base<(tolud&0xfff00000u) ||
        base>=0x100000000ull || longueur>0x100000000ull-base || (base&(longueur-1))) return false;
    uint64_t voisins[]={l->pont_efi.ep,l->pont_efi.dmi};
    for (unsigned i=0;i<2;i++) {
        uint64_t b=voisins[i]&~1ull;
        if ((voisins[i]&1) && ((b&4095) || (b>=base && b<base+longueur))) return false;
    }
    return true;
}

// Preuve de provenance avant EBS, sans déréférencer un handle ni exporter
// d'adresse d'image. Les valeurs impaires conservent le bit ImageHandle.
// 33 et 65 concernent le chipset, 4097 la fenêtre PCI. Aucun titre de propriété.
enum nova_producteur {
    NOVA_PI_FENETRE_PONT=4097, /* provenance seule, jamais titre chipset */
    NOVA_PI_DXE_BOOT=33, NOVA_PI_PONT_BOOT=65, NOVA_PI_AUTRE_BOOT=129,
    NOVA_PI_NON_BOOT=257, NOVA_PI_INCOHERENT=513, NOVA_PI_SANS_ROUTE=1025,
    NOVA_PI_SANS_IMAGE_CHARGEE=2049
};

static bool nova_meme_gcd(nova_get_descriptor lire, uint64_t adresse, const struct nova_gcd *e) {
    struct nova_gcd v={0};
    return !lire(adresse,&v) && v.base==e->base && v.taille==e->taille &&
        v.capacites==e->capacites && v.attributs==e->attributs && v.type==e->type &&
        v.image==e->image && v.appareil==e->appareil;
}

// Vérifier toute l'image, même si le PE est réparti entre code et données.
// Pas de trou, de recouvrement ni de page Runtime dans le producteur.
static bool nova_image_boot(const struct nova_carte *m, const EFI_LOADED_IMAGE_PROTOCOL *i) {
    uint64_t b=(uintptr_t)i->ImageBase;
    if (i->ImageCodeType!=EfiBootServicesCode || i->ImageDataType!=EfiBootServicesData ||
        !b || !i->ImageSize || i->ImageSize>UINT64_MAX-b) return false;
    uint64_t fin=b+i->ImageSize;
    while (b<fin) {
        uint64_t suite=b, prochain=fin;
        for (UINTN k=0;k<m->n;k+=m->pas) {
            EFI_MEMORY_DESCRIPTOR d;
            memcpy(&d,m->p+k,sizeof d);
            if (!d.NumberOfPages || (d.PhysicalStart&4095) ||
                d.NumberOfPages>(UINT64_MAX-d.PhysicalStart)/4096) return false;
            uint64_t z=d.PhysicalStart+4096*d.NumberOfPages;
            if (z<=b || d.PhysicalStart>=fin) continue;
            if (d.PhysicalStart>b) {
                if (d.PhysicalStart<prochain) prochain=d.PhysicalStart;
                continue;
            }
            if (suite!=b || (d.Type!=EfiBootServicesCode && d.Type!=EfiBootServicesData) ||
                (d.Attribute&(EFI_MEMORY_RUNTIME|EFI_MEMORY_RP))) return false;
            suite=z;
        }
        if (suite==b || (prochain<fin && prochain<suite)) return false;
        b=suite;
    }
    return true;
}

static bool nova_producteur_racine(const struct nova_carte *m, const EFI_LOADED_IMAGE_PROTOCOL *img,
                                  EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL *root) {
    EFI_GUID allocation={0xcf8034be,0x6768,0x4d8b,{0xb7,0x39,0x7c,0xce,0x68,0x3a,0x9f,0xbe}};
    void **ops=NULL;
    if (!root->ParentHandle ||
        gBS->HandleProtocol(root->ParentHandle,&allocation,(void **)&ops) ||
        !ops || nova_disponible(m,ops,false)<4*sizeof(*ops)) return false;
    for (unsigned j=0;j<4;j++) if (!nova_code_image(m,img,ops[j])) return false;
    return nova_code_image(m,img,(void *)root->Configuration) &&
        nova_code_image(m,img,(void *)root->Pci.Read) && nova_code_image(m,img,(void *)root->Mem.Read);
}

// Le handle d'allocation seul ne suffit jamais. Recouper la carte globale
// aux deux extrémités, la route PCI de la racine et les services en mémoire.
// Le noyau redémontrera la destination exacte, les exclusions et le décodage.
static uint32_t nova_producteur_mmio(const struct nova_carte *m, const struct nova_liste *l,
        const struct nova_gcd *e, const struct nova_dxe *dxe, uint64_t pci, uint64_t mch) {
    EFI_GUID charge=EFI_LOADED_IMAGE_PROTOCOL_GUID, pont=EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL_GUID;
    EFI_LOADED_IMAGE_PROTOCOL *img=NULL;
    EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL *root=NULL;
    nova_get_descriptor local=(nova_get_descriptor)dxe->avant[4];
    unsigned taille=(pci>>1)&7;
    if (!e->image || e->appareil || e->type!=3 || !e->taille || e->taille>UINT64_MAX-e->base ||
        !nova_disponible(m,(const void *)local,true) || (void *)local==(void *)dxe->get_map ||
        !nova_meme_gcd(local,e->base,e)) return NOVA_PI_INCOHERENT;
    EFI_STATUS etat=gBS->HandleProtocol(e->image,&charge,(void **)&img);
    if (etat==EFI_UNSUPPORTED || etat==EFI_NOT_FOUND) return NOVA_PI_SANS_IMAGE_CHARGEE;
    if (etat || !img || nova_disponible(m,img,false)<sizeof(*img) ||
        img->Revision!=EFI_LOADED_IMAGE_PROTOCOL_REVISION) return NOVA_PI_INCOHERENT;
    if (!nova_image_boot(m,img)) return NOVA_PI_NON_BOOT;
    if (!l->racine_unique || !(pci&1) || taille>2 ||
        gBS->HandleProtocol(l->racine_unique,&pont,(void **)&root) ||
        !root || nova_disponible(m,root,false)<sizeof(*root) ||
        !nova_disponible(m,(void *)root->Pci.Read,true) ||
        !nova_route_ecam(root,l,pci,mch,0x10000000ull>>taille)) return NOVA_PI_SANS_ROUTE;
    bool coeur=nova_code_image(m,img,(void *)dxe->get_map) && nova_code_image(m,img,(void *)local);
    bool pont_verifie=nova_producteur_racine(m,img,root);
    if (!nova_meme_gcd(local,e->base+e->taille-1,e) || !nova_meme_gcd(local,e->base,e) ||
        (coeur && pont_verifie)) return NOVA_PI_INCOHERENT;
    return coeur ? NOVA_PI_DXE_BOOT : pont_verifie ? NOVA_PI_PONT_BOOT : NOVA_PI_AUTRE_BOOT;
}

// Un ImageHandle seul ne désigne pas le propriétaire du décodeur.
// Exiger le producteur du pont unique et le code de ses deux protocoles.
static uint32_t nova_titulaire_pi(const struct nova_carte *m, const struct nova_liste *l,
                                const struct nova_gcd *e, const struct nova_dxe *dxe, uint64_t pcie, uint64_t mch) {
    uint32_t droits=(e->image ? 1u : 0u) | (e->appareil ? 2u : 0u);
    // Fenêtre productrice entière, sans translation. Même le rapprochement
    // du code d'allocation et de la route ne délègue aucun enfant du pont.
    bool hote_connu=false;
    for (size_t i=0;i<l->n_fonctions;i++) {
        const struct nova_a8_pci *h=l->fonctions+i;
        if (!h->segment && !h->bus && !h->devfn &&
            ((h->ident==0x9a148086 && h->classe==0x06000001) ||
             (h->ident==0x19108086 && h->classe==0x06000007))) hote_connu=true;
    }
    if (hote_connu && droits==1 && e->type==3 && l->racine_unique && (mch&1)) {
        size_t producteurs=0;
        for (size_t i=0;i<l->racines_fin;i++) {
            const struct nova_entree *p=l->entrees+i;
            if (p->titulaire.racine==l->racine_unique && !p->titulaire.segment &&
                p->r.source==NOVA_CONFIGURATION && p->r.role==NOVA_PRODUITE &&
                !p->r.espace && !p->r.translation && p->r.hote==e->base &&
                p->r.pci==e->base && p->r.longueur==e->taille) producteurs++;
        }
        if (producteurs) {
            if (producteurs!=1) return NOVA_PI_INCOHERENT;
            uint32_t origine=nova_producteur_mmio(m,l,e,dxe,pcie,mch);
            if (origine==NOVA_PI_PONT_BOOT) return NOVA_PI_FENETRE_PONT;
            return origine==NOVA_PI_DXE_BOOT ? NOVA_PI_AUTRE_BOOT : origine;
        }
    }
    // Limiter les recherches nouvelles aux enveloppes MCH et aux pages
    // MMIO candidates. La portée DMAR sera établie seulement après EBS.
    if (droits==1 && e->type==3 && (mch&1)) {
        for (size_t i=0;i<l->n_fonctions;i++) {
            const struct nova_a8_pci *h=l->fonctions+i;
            if (h->segment || h->bus || h->devfn) continue;
            uint64_t n=h->ident==0x9a148086 && h->classe==0x06000001 ? 0x20000 :
                       h->ident==0x19108086 && h->classe==0x06000007 ? 0x8000 : 0;
            if (n && (e->taille==4096 || (e->base==(mch&~1ull) && e->taille==n)))
                return nova_producteur_mmio(m,l,e,dxe,pcie,mch);
        }
    }
    unsigned taille=(pcie>>1)&7;
    if (!(pcie&1) || taille>2 || (pcie&~7ull)!=e->base ||
        e->taille!=(0x10000000ull>>taille) || !l->racine_unique || !e->image ||
        (e->appareil && e->appareil!=l->racine_unique)) return droits;
    EFI_GUID charge=EFI_LOADED_IMAGE_PROTOCOL_GUID, pont=EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL_GUID;
    EFI_LOADED_IMAGE_PROTOCOL *img=NULL;
    EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL *root=NULL;
    if (e->type==3 && !e->appareil &&
        !gBS->HandleProtocol(l->racine_unique,&pont,(void **)&root) &&
        root && nova_disponible(m,root,false)>=sizeof(*root) &&
        nova_route_ecam(root,l,pcie,mch,e->taille)) droits|=16;
    EFI_STATUS chargee=gBS->HandleProtocol(e->image,&charge,(void **)&img);
    // Un producteur non identifié reste tel. Un propriétaire Runtime
    // explicite, un protocole illisible ou une erreur inattendue font veto.
    if (chargee==EFI_UNSUPPORTED || chargee==EFI_NOT_FOUND) return droits;
    if (chargee || !img || nova_disponible(m,img,false)<sizeof(*img) ||
        img->Revision!=EFI_LOADED_IMAGE_PROTOCOL_REVISION ||
        img->ImageCodeType!=EfiBootServicesCode) return droits&3;
    // Une réservation de plateforme peut avoir été enregistrée par le
    // coeur DXE à partir de la remise initiale. Vérifier les deux services.
    if (e->type==1 && !e->appareil &&
        nova_code_image(m,img,(void *)dxe->get_map) &&
        nova_code_image(m,img,dxe->avant[4])) return droits|8;
    if (gBS->HandleProtocol(l->racine_unique,&pont,(void **)&root) ||
        !root || nova_disponible(m,root,false)<sizeof(*root) || root->SegmentNumber) return droits;
    if (nova_producteur_racine(m,img,root)) droits=(droits&3)|4;
    return droits;
}
static enum nova_pi nova_ressources_pi(struct nova_carte *m,struct nova_liste *l,
                                      struct nova_a8_rapport *r) {
    uint64_t pcie=r->pcie;
    struct nova_dxe *dxe=NULL;
    r->detail=1;
    enum nova_pi presence=nova_table_dxe(m,&dxe);
    if (presence!=NOVA_PI_COMPLET) return presence;
    size_t dispo=nova_disponible(m,dxe,false);
    r->detail=2;
    if (!nova_entete_pi(dxe,dispo)) {
        l->erreur=(struct nova_erreur_brute){NOVA_ERREUR_BRUTE,dispo,0,0};
        if (dispo>=sizeof(EFI_TABLE_HEADER)) {
            l->erreur.b=dxe->hdr.Signature;
            l->erreur.c=((uint64_t)dxe->hdr.HeaderSize<<32)|dxe->hdr.CRC32;
        }
        return NOVA_PI_INVALIDE;
    }
    r->detail=3;
    nova_get_map getter=dxe->get_map;
    struct nova_gcd *g=NULL; UINTN n=0;
    if (nova_code_dxe(m,(uintptr_t)getter,l,r)) {
        r->detail=4;
        r->statut=getter(&n,&g);
        if (r->statut || !g) return NOVA_PI_INVALIDE;
    } else {
        // PI 1.8, EFI_DXE_SERVICES + 56 (x64), GetMemorySpaceDescriptor.
        nova_get_descriptor local=(nova_get_descriptor)dxe->avant[4];
        l->table_dxe=(uintptr_t)dxe;
        l->entree_locale=(uintptr_t)local;
        struct nova_liste controle={0};
        if (!nova_code_dxe(m,(uintptr_t)local,&controle,r)) {
            l->deux_codes_donnees=l->cause==21 && controle.cause==21 &&
                l->erreur.b==EfiBootServicesData && controle.erreur.b==EfiBootServicesData;
            l->motif_local=controle.cause |
                nova_protections_dxe((uintptr_t)getter,(uintptr_t)local);
            return NOVA_PI_INVALIDE;
        }
        if ((uintptr_t)local==(uintptr_t)getter ||
            !nova_carte_par_adresse(local,nova_limite_physique(),&g,&n)) {
            l->motif_local=24;
            return NOVA_PI_INVALIDE;
        }
        l->constats|=8;
        l->cause=0;
        l->erreur=(struct nova_erreur_brute){0};
    }
    // Le service retourne un tableau alloué. Une nouvelle allocation peut
    // modifier la carte EFI; le pointeur et la longueur sont le contrat PI.
    struct nova_carte actuelle={0};
    r->detail=5;
    bool ok=n && n<=SIZE_MAX/sizeof(*g) && nova_carte_efi(&actuelle) &&
        nova_disponible(&actuelle,g,false)>=n*sizeof(*g);
    uint64_t fin=0;
    for (UINTN i=0;ok && i<n;i++) {
        struct nova_gcd *e=&g[i];
        r->detail=e->type>6 ? 6 : !e->taille ? 7 : e->base<fin ? 8 :
            e->taille>UINT64_MAX-e->base ? 9 : 0;
        if (r->detail) {
            l->erreur=(struct nova_erreur_brute){NOVA_ERREUR_BRUTE,e->base,e->taille,((uint64_t)i<<32)|e->type};
            ok=false;
            break;
        }
        fin=e->base+e->taille;
#ifdef NOVA_OBSERVER_XHCI
        nova_usb_identifier_producteur(&actuelle,l,e);
        nova_usb_gcd(e->base,e->taille,e->capacites,e->attributs,e->type,e->image,e->appareil);
#endif
        // PI Reserved, UC et géométrie exacte du décodeur PCIEXBAR activé.
        // La plage reste interdite à toute autre lecture, notamment DRHD.
        unsigned taille=(pcie>>1)&7;
        if (e->type==1 && !e->appareil && (e->capacites&31)==1 &&
            !(e->attributs & (0x800000000000201eull)) && (pcie&1) && taille<=2 &&
            (pcie&~7ull)==e->base && e->taille==(0x10000000ull>>taille))
            r->ecam_reserve=1;
        if (nova_mmio_pi_libre(e))
            ok=nova_extent_add(l,e->base,e->taille,false);
    }
    size_t exclus=0;
    for (UINTN i=0;ok && i<n;i++) if (g[i].type && !nova_mmio_pi_libre(&g[i])) exclus++;
    if (exclus && (exclus>NOVA_BUDGET_REMIS/sizeof(*l->faits_pi) ||
        gBS->AllocatePool(EfiLoaderData,exclus*sizeof(*l->faits_pi),(void **)&l->faits_pi))) ok=false;
    // Garder les exclusions séparément pour les opposer aussi aux décodeurs
    // chipset. Même une description affirmative de DMAR ne lève pas un conflit.
    for (UINTN i=0;ok && i<n;i++) {
        struct nova_gcd *e=&g[i];
        if (e->type!=0 && !nova_mmio_pi_libre(e)) {
            size_t k=l->pci+l->mmio+l->interdits;
            if (!nova_place(l)) {ok=false; break;}
            struct nova_extent plage={e->base,e->taille};
            memcpy(l->sortie+16*k,&plage,16);
            l->faits_pi[l->interdits++]=(struct nova_fait_pi){
                e->base,e->taille,e->capacites,e->attributs,e->type,nova_titulaire_pi(&actuelle,l,e,dxe,pcie,r->mch)};
        }
    }
    if (actuelle.p) gBS->FreePool(actuelle.p);
    gBS->FreePool(g);
    return ok ? NOVA_PI_COMPLET : NOVA_PI_INVALIDE;
}
// Fenêtres de transfert d'un pont PCI type 1, lecture de configuration seule.
static bool nova_fenetre_pref64(EFI_PCI_IO_PROTOCOL *io, uint32_t val, uint32_t *bas, uint32_t *haut) {
    uint32_t id, id2, val2, bas2, haut2;
    if (!nova_cfg32(io,0,&id) || !(id&0xffff) || (id&0xffff)==0xffff ||
        io->Pci.Read(io,EfiPciIoWidthUint32,0x28,1,bas) ||
        io->Pci.Read(io,EfiPciIoWidthUint32,0x2c,1,haut) ||
        !nova_cfg32(io,0x24,&val2) || val!=val2 ||
        io->Pci.Read(io,EfiPciIoWidthUint32,0x28,1,&bas2) ||
        io->Pci.Read(io,EfiPciIoWidthUint32,0x2c,1,&haut2) ||
        *bas!=bas2 || *haut!=haut2 || !nova_cfg32(io,0,&id2) || id!=id2) return false;
    // Fenêtre PCI préchargeable vide : base fff...fff00000, limite 000...000fffff.
    // La valeur tous-bits-à-un est ici une donnée du champ haut. Conserver
    // le refus général de cette valeur pour tout autre encodage ou statut EFI.
    return (*bas!=UINT32_MAX && *haut!=UINT32_MAX) ||
           (val==0x0001fff1 && *bas==UINT32_MAX && !*haut);
}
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
            if (!nova_fenetre_pref64(io,val,&b,&h)) return false;
            base|=(uint64_t)b<<32;
            haut|=(uint64_t)h<<32;
        }
        if (base<=haut) {
            struct nova_ressource r={.source=NOVA_PONT,.role=NOVA_PRODUITE,.pci=base,
                .attributs=pref ? 6 : 0,.granularite=tb ? 64 : 32};
            if (!nova_etendue(base,haut,&r.longueur) ||
                !nova_route_hote(l,base,r.longueur,&r.hote,&r.translation) ||
                !nova_inscrire(l,r)) return false;
            l->entrees[l->nombre-1].registre=pref ? 0x24 : 0x20;
        }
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
// Lecture conventionnelle de l'espace de configuration du System Agent par
// son propre handle EFI, même si aucune page MMIO ne peut être attribuée.
static void nova_pont_efi(struct nova_liste *l,EFI_PCI_IO_PROTOCOL *io,const struct nova_a8_pci *f) {
    if (!((f->ident==0x19108086 && (f->classe&255)==7) ||
          (f->ident==0x9a148086 && (f->classe&255)==1))) return;
    uint64_t ep[2],dmi[2]; uint32_t cap[2];
    for (unsigned i=0;i<2;i++) {
        uint32_t ident,classe;
        if (!nova_cfg32(io,0,&ident) || ident!=f->ident || !nova_cfg32(io,8,&classe) ||
            classe!=f->classe || !nova_cfg32(io,0xe4,&cap[i]) || !nova_paire(io,0x40,&ep[i]) ||
            !nova_paire(io,0x68,&dmi[i])) return;
    }
    if (ep[0]==ep[1] && dmi[0]==dmi[1] && cap[0]==cap[1]) {
        l->pont_efi.magic=0x31304f524248564eull; /* NVHBRO01 */
        l->pont_efi.cap=cap[0]; l->pont_efi.ep=ep[0]; l->pont_efi.dmi=dmi[0];
    }
}
static void nova_hote(struct nova_a8_rapport *r, EFI_HANDLE *enfants, EFI_GUID *pci, struct nova_liste *l) {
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
            nova_pont_efi(l,io,f);
            return;
        }
    }
}

// Intel 631120-002 §7.1.2/5, SPI du PCH 500 on-package. Le BAR fixe
// est une exclusion CPU, y compris si une autre ressource revendique sa page.
static const struct nova_a8_pci *nova_profil_spi(const struct nova_liste *l) {
    if (!l->titulaire.racine || l->titulaire.bus || l->titulaire.devfn!=0xfd) return NULL;
    const struct nova_a8_pci *f=NULL;
    for (size_t i=0;i<l->n_fonctions;i++) {
        const struct nova_a8_pci *p=&l->fonctions[i];
        if (p->segment!=l->titulaire.segment || p->bus || p->devfn!=0xfd) continue;
        if (f || p->ident!=0xa0a48086 || p->header || p->classe>>8!=0x0c8000) return NULL;
        f=p;
    }
    return f;
}
// Intel 631119, Memory Map, et 631120 §7.1 : cible interne DMI,
// hors des fenêtres productrices des ports PCIe. Ne jamais inférer une
// traduction de la fenêtre la plus proche. On borne le conflit uniquement.
static bool nova_spi_interne(const struct nova_liste *l,uint64_t base) {
    if (l->titulaire.segment || !l->racines_fin) return false;
    bool tgl=false, memoire=false;
    for (size_t i=0;i<l->n_fonctions;i++) {
        const struct nova_a8_pci *f=&l->fonctions[i];
        if (f->segment) return false;
        if (!f->bus && !f->devfn && f->ident==0x9a148086 && f->classe==0x06000001) tgl=true;
    }
    for (size_t i=0;i<l->racines_fin;i++) {
        const struct nova_entree *e=&l->entrees[i];
        const struct nova_ressource *r=&e->r;
        if (e->titulaire.racine!=l->titulaire.racine) return false;
        if (r->espace) continue;
        if (r->translation || r->pci!=r->hote || !nova_intervalle(r->pci,r->longueur) ||
            (r->pci<base+4096 && base<r->pci+r->longueur)) return false;
        memoire=true;
    }
    return tgl && memoire;
}
static bool nova_spi_fixe(struct nova_liste *l, EFI_PCI_IO_PROTOCOL *io,uint32_t bar,
                          const struct nova_a8_pci *f,bool decrit) {
    if (!f || !(bar&~4095u) || (bar&0xff7)) return false;
    uint32_t commande=0;
    for (unsigned tour=0;tour<2;tour++) {
        uint32_t id,cc,cmd,lu;
        if (!nova_cfg32(io,0,&id) || id!=f->ident || !nova_cfg32(io,8,&cc) ||
            cc!=f->classe || !nova_cfg32(io,4,&cmd) || !nova_cfg32(io,16,&lu) ||
            lu!=bar || (tour && commande!=(cmd&0xffff))) {l->cause=10; return false;}
        commande=cmd&0xffff;
    }
    l->erreur.c|=(1ull<<48)|((uint64_t)commande<<24);
    // BAR programmé, MSE actif ou inactif : exclure toute la page dans les deux cas.
    uint64_t base=bar&~4095u, hote=0, offset=0;
    struct nova_route_photo photo={0};
    uint64_t distance=UINT64_MAX;
    for (size_t i=0;i<l->racines_fin;i++) {
        const struct nova_entree *e=&l->entrees[i];
        const struct nova_ressource *w=&e->r;
        if (e->titulaire.racine!=l->titulaire.racine || w->espace) continue;
        if (!nova_intervalle(w->pci,w->longueur) || !nova_intervalle(w->hote,w->longueur)) {
            l->cause=12; return false;
        }
        photo.fenetres++;
        uint64_t fin=w->pci+w->longueur;
        if (w->role==NOVA_PRODUITE && w->pci<=base && base+4096<=fin) photo.productrices++;
        uint64_t ecart=base>=fin ? base-(fin-1) : w->pci>base ? w->pci-base : 0;
        if (ecart<distance || (ecart==distance && w->pci<photo.pci)) {
            distance=ecart; photo.pci=w->pci; photo.hote=w->hote; photo.longueur=w->longueur;
        }
    }
    bool interne=!decrit && !photo.productrices && nova_spi_interne(l,base);
    if (interne) {
        hote=base;
        l->constats|=16;
    } else if (!photo.productrices || !nova_route_hote(l,base,4096,&hote,&offset) || (hote&4095)) {
        l->route=photo; l->allocation_spi=nova_allocation_spi(base,l->appareil); l->cause=12; return false;
    }
    struct nova_ressource fixe={.source=NOVA_SPI_FIXE,.role=NOVA_CONSOMMEE,
        .hote=hote,.pci=base,.longueur=4096,.translation=offset,.granularite=32,.attributs=bar&15};
    if (interne) fixe.role=NOVA_INDETERMINEE;
    if (decrit) {
        struct nova_ressource *ancienne=&l->entrees[l->nombre-1].r;
        if (ancienne->source!=NOVA_BAR || ancienne->hote!=hote || ancienne->longueur!=4096 ||
            ancienne->pci!=base || ancienne->translation!=offset) {l->cause=14; return false;}
        *ancienne=fixe;
    } else if (!nova_inscrire(l,fixe)) return false;
    l->entrees[l->nombre-1].commande=commande;
    l->entrees[l->nombre-1].registre=16;
    l->cause=0;
    return true;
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
        const struct nova_a8_pci *spi=!index && !entete ? nova_profil_spi(l) : NULL;
        // Intel 631119, table D31:F5 UP3/UP4, steppings publiés.
        if (spi) {
            uint8_t rev=(uint8_t)spi->classe;
            if (rev!=0 && rev!=0x10 && rev!=0x20) {
                r->etape=16; l->cause=15;
                l->erreur=(struct nova_erreur_brute){NOVA_ERREUR_BRUTE,lo,0,(uint64_t)rev<<32};
                return false;
            }
        }
        if (spi && (!(lo&~4095u) || (lo&0xff7))) {
            r->etape=16; l->cause=13;
            l->erreur=(struct nova_erreur_brute){NOVA_ERREUR_BRUTE,lo,0,0};
            return false;
        }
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

        void *p=NULL;
        r->etape=15;
        if (!io->GetBarAttributes) return false;
        r->statut=io->GetBarAttributes(io,index,NULL,&p);
        if (r->statut==EFI_UNSUPPORTED && !lo && !p) continue;
        if (r->statut || !p) return false;
        size_t avant=l->pci;
        r->etape=16;
        bool vide=false;
        l->erreur=(struct nova_erreur_brute){NOVA_ERREUR_BRUTE,lo,hi,0};
        bool ok=nova_decrire(p,l,false,lo==0 && hi==0 ? &vide : NULL);
        gBS->FreePool(p);
        if (!ok) {
            if (!index && !entete && !j && avant==l->pci && l->cause==8 &&
                (l->erreur.c==0x10079 || l->erreur.c==0x18779) && nova_spi_fixe(l,io,lo,spi,false))
                continue;
            return false;
        }
        if (vide) continue;
        r->etape=17;
        struct nova_ressource bar=l->derniere;
        uint64_t hote=0,offset=0;
        if (avant+1!=l->pci || bar.pci!=base ||
            !nova_route_hote(l,base,bar.longueur,&hote,&offset) ||
            hote!=bar.hote || offset!=bar.translation ||
            (bar.granularite && bar.granularite!=(type==2 ? 64u : 32u)) ||
            ((bar.attributs&6)==6 && !(lo&8))) return false;
        uint64_t len=nova_u64(l->sortie+16*avant+8);
        uint64_t limite=type==1 ? (1ull<<20) : (1ull<<32);
        if ((len&(len-1)) || (base&(len-1)) ||
            (type!=2 && (base>=limite || len>limite-base))) return false;
        l->entrees[l->nombre-1].registre=r->detail&255;
        if (spi && !nova_spi_fixe(l,io,lo,spi,true)) {
            r->etape=16;
            return false;
        }
#ifdef NOVA_OBSERVER_XHCI
        if (!index && !entete) nova_usb_bar_validee(io,base,hote,len,l->titulaire.racine);
#endif
    }
    return true;
}

static void nova_ressources(struct nova_a8_rapport *r, EFI_HANDLE *enfants, struct nova_liste *l) {
    struct nova_carte carte={0};
    EFI_GUID guid=EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL_GUID, pci=EFI_PCI_IO_PROTOCOL_GUID;
    EFI_HANDLE *racines=NULL; UINTN n=0;
    struct nova_erreur_brute refus_spi={0};
    struct nova_route_photo route_spi={0};
    uint16_t segment_spi=0;
    unsigned allocation_spi=0;
    nova_hote(r,enfants,&pci,l);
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
        if (root->SegmentNumber>UINT16_MAX) goto fin;
        r->segment=root->SegmentNumber;
        l->titulaire=(struct nova_proprietaire){.racine=racines[i],.segment=r->segment};
        r->etape=7;
        r->statut=root->Configuration(root,&p);
        if (r->statut || !p) goto fin;
        r->etape=8;
        if (!nova_decrire(p,l,true,NULL)) goto fin;
    }
    if (n==1) l->racine_unique=racines[0];
    l->racines_fin=l->nombre; l->fonctions=r->pci; l->n_fonctions=r->nombre;
    for (UINTN i=0;i<r->nombre;i++) {
        EFI_PCI_IO_PROTOCOL *io=NULL;
        const struct nova_a8_pci *f=&r->pci[i];
        r->segment=f->segment; r->bus=f->bus; r->devfn=f->devfn;
        r->etape=9; r->detail=f->header;
        r->statut=gBS->HandleProtocol(enfants[i],&pci,(void **)&io);
        if (r->statut || !io || f->header>1) goto fin;
        EFI_HANDLE parent=NULL;
        EFI_DEVICE_PATH_PROTOCOL *chemin=NULL;
        EFI_GUID g_chemin=EFI_DEVICE_PATH_PROTOCOL_GUID;
        if (gBS->HandleProtocol(enfants[i],&g_chemin,(void **)&chemin) || !chemin ||
            gBS->LocateDevicePath(&guid,&chemin,&parent) || !parent) goto fin;
        bool couvert=false;
        for (size_t j=0;j<l->racines_fin;j++) {
            const struct nova_entree *e=&l->entrees[j];
            if (e->r.espace!=2 || e->titulaire.segment!=f->segment ||
                f->bus<e->r.pci || f->bus>=e->r.pci+e->r.longueur) continue;
            if (e->titulaire.racine!=parent) goto fin;
            couvert=true;
        }
        if (!couvert) goto fin;
        l->titulaire=(struct nova_proprietaire){parent,f->segment,f->bus,f->devfn,f->secondaire,f->dernier};
        uint32_t rom;
        r->etape=10; r->detail=f->header ? 0x38 : 0x30;
        if (!nova_cfg32(io,r->detail,&rom)) goto fin;
        if (rom&1) {r->etape=11; goto fin;}
        r->etape=12; r->detail=0x20;
        if (f->header && ((f->classe>>8)==0x060401 || !nova_fenetres_pont(io,l))) goto fin;
        l->appareil=enfants[i];
        if (!nova_barres(r,io,f->header,l)) {
            if (refus_spi.magic || r->etape!=16 || r->detail!=0x10 || l->cause!=12 || !nova_profil_spi(l)) goto fin;
            // Poursuivre les fonctions suivantes, dont la NIC intégrée. Une
            // route SPI indéterminée interdit toujours la remise de tous les mappings.
            refus_spi=l->erreur; route_spi=l->route; segment_spi=f->segment;
            allocation_spi=l->allocation_spi;
            continue;
        }
        l->fonctions_finies++;
    }
    if (refus_spi.magic) goto fin;
    r->etape=18; r->detail=0; r->segment=0; r->bus=0; r->devfn=0; r->statut=0;
    l->erreur=(struct nova_erreur_brute){0};
    // Les appels PCI/FreePool peuvent changer les descripteurs du firmware.
    // Utiliser une carte actuelle pour valider la table et le code DXE.
    gBS->FreePool(carte.p);
    carte=(struct nova_carte){0};
    if (!nova_carte_efi(&carte)) {r->detail=10; goto fin;}
    enum nova_pi pi=nova_ressources_pi(&carte,l,r);
    // Les deux pointeurs DXE sont dans des pages de données. Aucun appel
    // effectué, aucune carte PI partielle à interpréter. Garder uniquement
    // les exclusions PCI complètes. Une erreur de carte reste bloquante.
    if (pi==NOVA_PI_INVALIDE) {
        if (r->detail!=3 || !l->deux_codes_donnees ||
            l->mmio || l->interdits || r->ecam_reserve) goto fin;
        l->constats|=32;
        l->cause=0;
        l->erreur=(struct nova_erreur_brute){0};
    }
    // Les exclusions fixes occupent le préfixe PCI du format privé. Nombre
    // borné par le budget de remise. Les fenêtres PI qui suivent restent intactes.
    size_t fixes=0;
    for (size_t i=0;i<l->nombre;i++) if (l->entrees[i].r.source==NOVA_SPI_FIXE) fixes++;
    if (fixes) {
        size_t k=0;
        for (unsigned passe=0;passe<2;passe++) {
            for (size_t i=0;i<l->nombre;i++) {
                const struct nova_ressource *e=&l->entrees[i].r;
                if (e->espace || (e->source==NOVA_SPI_FIXE)!=(passe==0)) continue;
                struct nova_extent ex={e->hote,e->longueur};
                memcpy(l->sortie+16*k++,&ex,16);
            }
        }

    }
    r->pi=pi==NOVA_PI_COMPLET;
    r->etape=0; r->detail=l->constats; r->segment=0; r->bus=0; r->devfn=0; r->statut=0;
    r->n_pci=l->pci; r->n_mmio=l->mmio; r->n_exclus=l->interdits;
#ifdef NOVA_OBSERVER_XHCI
    if (!(l->constats&48)) nova_usb_photographier_bus(r,enfants);
#endif
fin:
    if (refus_spi.magic) {
        r->etape=16; r->detail=0x10; r->segment=segment_spi; r->bus=0; r->devfn=0xfd;
        r->statut=0; l->cause=12; l->erreur=refus_spi; l->route=route_spi; l->allocation_spi=allocation_spi;
    }
    r->cause=l->cause;
    if (l->plein) r->etape=19;
    if (racines) gBS->FreePool(racines);
    if (carte.p) gBS->FreePool(carte.p);
}
