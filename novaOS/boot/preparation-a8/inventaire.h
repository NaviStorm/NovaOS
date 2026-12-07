// SPDX-License-Identifier: MIT
// Extension privée du chargeur USB Limine. Les bases physiques sont descriptives.
// Le noyau vérifie la provenance et les exclusions avant tout accès MMIO.
#include <efi.h>

struct nova_a8_pci {
    uint16_t segment;
    uint8_t bus, devfn;
    uint32_t ident, classe;
    uint8_t header, primaire, secondaire, dernier;
};
struct nova_a8_rapport {
    uint8_t magic[8], confiance, complet;
    uint16_t nombre;
    char modele[64];
    uint32_t reserve;
    uint32_t octets, observations;
    uint16_t etape, detail, segment;
    uint8_t bus, devfn;
    uint64_t statut, pcie, mch;
    uint8_t hote, pi, ecam_reserve, cause;
    uint32_t n_pci, n_mmio, n_exclus;
    struct nova_a8_pci pci[];
};
_Static_assert(__builtin_offsetof(struct nova_a8_rapport,pci)==136, "remise PCI R2");
// Budget de mémoire du diagnostic pré-OS. Allocation proportionnelle à la collecte.
#define NOVA_BUDGET_REMIS (1024u * 1024u)

#include "nova_observations_pcie.h"
#include "nova_ressources_mmio.h"

static struct nova_cfg nova_configurer_lecture(EFI_HANDLE enfant, EFI_PCI_IO_PROTOCOL *io,
                                               const struct nova_a8_pci *f) {
    struct nova_cfg c = {.io=io};
    EFI_GUID chemin = EFI_DEVICE_PATH_PROTOCOL_GUID, pont = EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL_GUID;
    EFI_DEVICE_PATH_PROTOCOL *reste = NULL;
    EFI_HANDLE parent = NULL;
    EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL *root = NULL;
    if (gBS->HandleProtocol(enfant, &chemin, (void **)&reste) || !reste ||
        gBS->LocateDevicePath(&pont, &reste, &parent) || !parent || parent == enfant ||
        gBS->HandleProtocol(parent, &pont, (void **)&root) || !root ||
        root->SegmentNumber != f->segment || !root->Pci.Read) return c;
    c.adresse = ((uint64_t)f->bus << 24) | ((uint64_t)(f->devfn >> 3) << 16) |
                ((uint64_t)(f->devfn & 7) << 8);
    UINT32 id, classe;
    if (!root->Pci.Read(root, EfiPciIoWidthUint32, c.adresse, 1, &id) && id == f->ident &&
        !root->Pci.Read(root, EfiPciIoWidthUint32, c.adresse | 8, 1, &classe) && classe == f->classe)
        c.racine = root;
    return c;
}

static bool nova_flag(CHAR16 *nom, uint8_t attendu, bool optionnel) {
    EFI_GUID global = EFI_GLOBAL_VARIABLE;
    uint8_t valeur = 0xff;
    UINTN n = sizeof(valeur);
    EFI_STATUS s = gRT->GetVariable(nom, &global, NULL, &n, &valeur);
    return (s == EFI_NOT_FOUND && optionnel) || (!s && n == 1 && valeur == attendu);
}

// Fonction Ethernet type 0 uniquement. Lecture de configuration conventionnelle
// via son handle EFI, sans sizing de BAR, MMIO, reset ou écriture de commande.
// Les octets de bus ne sont définis par PCI que pour un pont de type 1.
static void nova_eth_config(EFI_PCI_IO_PROTOCOL *io, struct nova_a8_pci *f) {
    UINT32 cs, bar;
    if (io->Pci.Read(io,EfiPciIoWidthUint32,4,1,&cs) ||
        io->Pci.Read(io,EfiPciIoWidthUint32,0x10,1,&bar)) return;
    f->primaire = (cs & 7) | 0x80;
    // Attributs uniquement : aucune déduction de taille ou de propriété.
    f->secondaire = bar == 0 || bar == UINT32_MAX ? 0 : (0x80 | (bar & (bar & 1 ? 3 : 15)));
    UINT8 caps = 0, pos = 0;
    if ((cs & (1u << 20)) &&
        (io->Pci.Read(io,EfiPciIoWidthUint8,0x34,1,&pos) || !pos)) return;
    uint64_t vus = 0;
    while (pos) {
        if (pos < 0x40 || (pos & 3)) return;
        uint64_t bit = (uint64_t)1 << (pos / 4);
        if (vus & bit) return;
        UINT16 entete;
        if (io->Pci.Read(io,EfiPciIoWidthUint16,pos,1,&entete)) return;
        UINT8 id = entete & 255;
        unsigned longueur = 4;
        if (id == 0xff) return;
        if (id == 5 || id == 0x11) {
            UINT16 ctrl;
            if (io->Pci.Read(io,EfiPciIoWidthUint16,pos+2,1,&ctrl)) return;
            UINT8 present = id == 5 ? 1 : 4;
            if (caps & present) return;
            if (id == 5 && (((ctrl >> 1) & 7) > 5 || ((ctrl >> 4) & 7) > ((ctrl >> 1) & 7))) return;
            longueur = id == 0x11 ? 12 : (ctrl & 0x80 ? 16 : 12);
            if (id == 5 && (ctrl & 0x100)) longueur += 8;
            caps |= present;
            if (ctrl & (id == 5 ? 1u : 0x8000u)) caps |= present << 1;
        }
        if (pos + longueur > 256u) return;
        uint64_t plage = ((1ull << (longueur / 4)) - 1) << (pos / 4);
        if (vus & plage) return;
        vus |= plage;
        pos = entete >> 8;
    }
    f->dernier = 0x80 | caps;
}

// Le protocole PI SMBIOS fournit un enregistrement de type 1, nom de produit à l'index 5.
// Vérifier aussi la borne du descripteur RAM UEFI avant de parcourir les chaînes.
typedef struct nova_smbios nova_smbios;
typedef EFI_STATUS (EFIAPI *nova_next)(nova_smbios *, UINT16 *, UINT8 *, void **, EFI_HANDLE *);
struct nova_smbios { void *add, *update, *remove; nova_next next; };

static void nova_modele(char sortie[64]) {
    EFI_GUID guid = {0x03583ff6,0xcb36,0x4940,{0x94,0x7e,0xb9,0xb3,0x9f,0x4a,0xfa,0xf7}};
    nova_smbios *s = NULL;
    uint16_t handle = 0xfffe;
    uint8_t type = 1, *p = NULL;
    if (gBS->LocateProtocol(&guid, NULL, (void **)&s) || !s || !s->next ||
        s->next(s, &handle, &type, (void **)&p, NULL) || !p) return;
    UINTN n = 0, stride = 0, cle = 0;
    UINT32 version = 0;
    if (gBS->GetMemoryMap(&n, NULL, &cle, &stride, &version) != EFI_BUFFER_TOO_SMALL ||
        stride < sizeof(EFI_MEMORY_DESCRIPTOR) || stride > 1024 || n > 1024*1024) return;
    UINTN taille = n + 4*stride;
    void *carte = NULL;
    if (gBS->AllocatePool(EfiLoaderData, taille, &carte)) return;
    n = taille;
    if (!gBS->GetMemoryMap(&n, carte, &cle, &stride, &version) && n <= taille &&
        stride >= sizeof(EFI_MEMORY_DESCRIPTOR) && n % stride == 0) {
        for (UINTN i = 0; i < n; i += stride) {
            EFI_MEMORY_DESCRIPTOR *d = (void *)((uint8_t *)carte+i);
            if ((d->Type != EfiBootServicesData && d->Type != EfiRuntimeServicesData &&
                 d->Type != EfiACPIReclaimMemory && d->Type != EfiACPIMemoryNVS) ||
                (d->Attribute & EFI_MEMORY_RP) || (uintptr_t)p < d->PhysicalStart ||
                d->NumberOfPages > (UINT64_MAX-d->PhysicalStart)/4096) continue;
            uint64_t end = d->PhysicalStart + d->NumberOfPages*4096;
            if ((uintptr_t)p >= end) continue;
            size_t lim = end-(uintptr_t)p;
            if (lim > 65535) lim = 65535;
            if (lim < 6 || p[0] != 1 || p[1] < 6 || p[1] >= lim || !p[5]) break;
            size_t off = p[1];
            for (unsigned index = 1; off < lim && p[off]; index++) {
                size_t start = off;
                while (off < lim && p[off]) off++;
                if (off == lim) break;
                if (index == p[5]) {
                    size_t l = off-start;
                    if (l > 0 && l < 64) {
                        bool ok = true;
                        for (size_t j=start; j<off; j++) if (p[j]<32 || p[j]>126) ok=false;
                        if (ok) memcpy(sortie, p+start, l);
                    }
                    break;
                }
                off++;
            }
            break;
        }
    }
    gBS->FreePool(carte);
}

// Annexe descriptive dans la remise privée. En cas d'échec aucun intervalle
// utilisable par le mappeur n'est sérialisé, même si plusieurs BAR ont été lus.
#define NOVA_FAITS_V1 0x46590001u
#define NOVA_FAITS_V3 0x46590003u
struct nova_statistiques {
    uint64_t magic;
    uint32_t fixes, fonctions_finies, exclusions_pci, attribuees, incertaines, reserve;
};
struct nova_fixe {
    uint64_t hote;
    uint32_t bar;
    uint16_t commande,segment;
    uint8_t bus,devfn;
    uint8_t reserve[6];
};
_Static_assert(sizeof(struct nova_fixe)==24 && sizeof(struct nova_statistiques)==32,"faits PCI");
static struct nova_a8_rapport *nova_inventaire(void) {
    struct nova_a8_rapport initial={0}, *r=&initial;
    struct nova_liste l={0};
    EFI_HANDLE *handles=NULL;
    UINTN count=0;
    memset(r, 0, sizeof(*r));
    memcpy(r->magic, "NVPCIR02", 8);
    if (nova_flag(L"SecureBoot",1,false) && nova_flag(L"SetupMode",0,false) &&
        nova_flag(L"AuditMode",0,true)) r->confiance = 1;
    else if (nova_flag(L"SecureBoot",0,false) &&
             (nova_flag(L"SetupMode",0,false) || nova_flag(L"SetupMode",1,false))) r->confiance = 2;
    else goto fin;
    nova_modele(r->modele);
    EFI_GUID pci = EFI_PCI_IO_PROTOCOL_GUID;

    r->etape=1;
    r->statut=gBS->LocateHandleBuffer(ByProtocol, &pci, NULL, &count, &handles);
    if (r->statut || !handles || !count) goto fin;
    r->etape=2;
    if (count > (NOVA_BUDGET_REMIS-sizeof(*r))/(2*sizeof(*r->pci))) goto fin;
    size_t capacite=sizeof(*r)+2*count*sizeof(*r->pci);
    if (gBS->AllocatePool(EfiLoaderData,capacite,(void **)&r)) {r=&initial; goto fin;}
    memset(r,0,capacite);
    memcpy(r,&initial,sizeof(*r));
    {
        UINTN observations = 0;

        for (UINTN i=0; i<count; i++) {
            EFI_PCI_IO_PROTOCOL *io = NULL;
            UINTN seg, bus, dev, fn;
            UINT32 id, classe, hdr, pont = 0;
            r->etape=3; r->detail=(uint16_t)i;
            if (gBS->HandleProtocol(handles[i], &pci, (void **)&io) || !io ||
                io->GetLocation(io,&seg,&bus,&dev,&fn) || seg>65535 || bus>255 || dev>31 || fn>7 ||
                io->Pci.Read(io,EfiPciIoWidthUint32,0,1,&id) || (id&65535)==65535 ||
                io->Pci.Read(io,EfiPciIoWidthUint32,8,1,&classe) ||
                io->Pci.Read(io,EfiPciIoWidthUint32,12,1,&hdr)) break;
            uint8_t kind=(hdr>>16)&127;
            if (kind==1 && io->Pci.Read(io,EfiPciIoWidthUint32,24,1,&pont)) break;
            r->pci[i]=(struct nova_a8_pci){seg,bus,dev*8+fn,id,classe,kind,pont,pont>>8,pont>>16};
            if (kind == 0 && (classe >> 16) == 0x0200)
                nova_eth_config(io, &r->pci[i]);
            unsigned base = classe >> 24;
            if (kind == 1 || base == 1 || base == 2 || (classe >> 16) == 0x0c03) {
                {
                    nova_notation_pcie(nova_configurer_lecture(handles[i], io, &r->pci[i]), &r->pci[i], i, &r->pci[count + observations]);
                    observations++;
                }
            }
            r->nombre++;
        }
        r->complet = r->nombre == count;
        if (r->complet) {
            r->observations=observations;
            l.limite=(NOVA_BUDGET_REMIS-sizeof(*r))/16-count-observations;
            nova_ressources(r, handles, &l);
        }
    }
fin:;
    size_t entete=sizeof(*r)+16*((size_t)r->nombre+r->observations);
    size_t longueur=r->etape==0 ? 16*(l.pci+l.mmio+l.interdits) : 0;
    bool brut=(r->etape==16 || r->etape==18) && l.erreur.magic==NOVA_ERREUR_BRUTE &&
        entete<=NOVA_BUDGET_REMIS-sizeof(l.erreur);
    bool provenance=brut && r->etape==18 && r->detail==3 && l.table_dxe &&
        entete<=NOVA_BUDGET_REMIS-sizeof(l.erreur)-24;
    bool route=brut && r->etape==16 && r->cause==12 &&
        entete<=NOVA_BUDGET_REMIS-sizeof(l.erreur)-sizeof(l.route);
    bool pont=(route || provenance) && l.pont_efi.magic;
    if (route) l.erreur.c|=(uint64_t)l.allocation_spi<<56;
    struct nova_statistiques stats={.magic=0x313054415453564eull, /* NVSTAT01 */
        .fonctions_finies=l.fonctions_finies,.exclusions_pci=l.pci};
    for (size_t i=0;i<l.nombre;i++) {
        const struct nova_ressource *e=&l.entrees[i].r;
        if (e->espace) continue;
        stats.fixes+=e->source==NOVA_SPI_FIXE;
        stats.attribuees+=e->role==NOVA_ATTRIBUEE || e->role==NOVA_CONSOMMEE;
        stats.incertaines+=e->role==NOVA_ALLOCATION || e->role==NOVA_INDETERMINEE ||
            e->role==NOVA_NON_ATTRIBUEE;
    }
    size_t corps=entete+longueur+(brut ? sizeof(l.erreur) : 0)+(provenance ? 24 : 0)+(route ? sizeof(l.route) : 0)+(pont ? sizeof(l.pont_efi) : 0);
    bool natif=r->complet && !r->etape && l.pci && l.fonctions_finies==r->nombre;
    size_t annexe=sizeof(stats)+stats.fixes*sizeof(struct nova_fixe)
        +(natif ? l.pci*sizeof(struct nova_origine_pci)+l.interdits*sizeof(struct nova_fait_pi) : 0);
    if (r->complet && annexe<=NOVA_BUDGET_REMIS && corps<=NOVA_BUDGET_REMIS-annexe) {
        r->reserve=natif ? NOVA_FAITS_V3 : NOVA_FAITS_V1;
        r->octets=corps+annexe;
    } else if (r->complet) {
        // Aucun repli vers une ancienne remise qui perdrait les exclusions fixes.
        r->etape=19; r->n_pci=r->n_mmio=r->n_exclus=0; r->pi=r->ecam_reserve=0;
        brut=provenance=route=pont=false; longueur=0; r->octets=entete;
    } else r->octets=corps;
    struct nova_a8_rapport *final=ext_mem_alloc(r->octets);
    memcpy(final,r,entete);
    if (brut) memcpy((uint8_t *)final+entete,&l.erreur,sizeof(l.erreur));
    if (route) memcpy((uint8_t *)final+entete+sizeof(l.erreur),&l.route,sizeof(l.route));
    if (provenance) {
        uint64_t etat[]={l.table_dxe,l.entree_locale,l.motif_local};
        memcpy((uint8_t *)final+entete+sizeof(l.erreur),etat,sizeof etat);
    }
    if (pont) memcpy((uint8_t *)final+corps-sizeof(l.pont_efi),&l.pont_efi,sizeof(l.pont_efi));
    if (longueur) memcpy((uint8_t *)final+entete,l.sortie,longueur);
    if (r->reserve==NOVA_FAITS_V1 || r->reserve==NOVA_FAITS_V3) {
        uint8_t *p=(uint8_t *)final+corps;
        if (natif) {
            if (l.interdits) {
                size_t octets=l.interdits*sizeof(*l.faits_pi);
                memcpy(p,l.faits_pi,octets);
                p+=octets;
            }
            // Même ordre que les exclusions CPU, SPI en tête.
            size_t k=0;
            for (unsigned passe=0;passe<2;passe++) for (size_t i=0;i<l.nombre;i++) {
                const struct nova_entree *e=&l.entrees[i];
                if (e->r.espace || (e->r.source==NOVA_SPI_FIXE)!=(passe==0)) continue;
                struct nova_origine_pci t={e->r.hote,e->r.pci,e->r.longueur,
                    e->titulaire.segment,e->titulaire.bus,e->titulaire.devfn,
                    e->r.source,e->r.role,e->registre,0};
                if (k++>=l.pci) break;
                memcpy(p,&t,sizeof t); p+=sizeof t;
            }
            if (k!=l.pci) final->complet=0;
        }
        for (size_t i=0;i<l.nombre;i++) {
            const struct nova_entree *e=&l.entrees[i];
            if (e->r.source!=NOVA_SPI_FIXE) continue;
            struct nova_fixe fixe={.hote=e->r.hote,.bar=(uint32_t)e->r.pci|e->r.attributs,
                .commande=e->commande,.segment=e->titulaire.segment,
                .bus=e->titulaire.bus,.devfn=e->titulaire.devfn};
            memcpy(p,&fixe,sizeof fixe); p+=sizeof fixe;
        }
        memcpy(p,&stats,sizeof stats);
    }
    if (l.faits_pi) gBS->FreePool(l.faits_pi);
    if (l.entrees) gBS->FreePool(l.entrees);
    if (l.sortie) gBS->FreePool(l.sortie);
    if (r!=&initial) gBS->FreePool(r);
    if (handles) gBS->FreePool(handles);
    return final;
}

#include "nova_collecte_pci.h"
