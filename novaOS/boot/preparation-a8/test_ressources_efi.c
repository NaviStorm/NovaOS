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
// Double du firmware : lectures PCI de configuration uniquement, BAR0 non nul
// et premier End Tag vide comme sur le Dynabook. Aucune opération MMIO fournie.
static unsigned mode_spi, tours_spi;
static EFI_STATUS EFIAPI config_spi(EFI_PCI_IO_PROTOCOL *p, EFI_PCI_IO_PROTOCOL_WIDTH w,
                                    UINT32 off,UINTN n,void *v) {
    assert(p==&io && w==EfiPciIoWidthUint32 && n==1);
    uint32_t valeur=0;
    switch (off) {
        case 0: valeur=0xa0a48086; break;
        case 4: valeur=mode_spi==1 ? 0 : mode_spi==6 ? 0x402 : 2; break;
        case 8: valeur=0x0c800020; break;
        case 16: valeur=0xfe010000;
            if (mode_spi==2 && tours_spi>=2) valeur^=4096;
            tours_spi++; break;
        default: assert(off>=20 && off<=36);
    }
    memcpy(v,&valeur,4); return EFI_SUCCESS;
}
static unsigned modifier_cap;
static EFI_STATUS EFIAPI config_pont(EFI_PCI_IO_PROTOCOL *p, EFI_PCI_IO_PROTOCOL_WIDTH w,
                                     UINT32 off,UINTN n,void *v) {
    assert(p==&io && w==EfiPciIoWidthUint32 && n==1);
    uint32_t mot;
    switch(off) {
        case 0: mot=0x19108086; break;
        case 8: mot=0x06000007; break;
        case 0xe4: mot=modifier_cap ? modifier_cap++ : (1u<<23); break;
        case 0x40: mot=0x12001; break;
        case 0x68: mot=0x34001; break;
        case 0x44: case 0x6c: mot=0; break;
        default: abort();
    }
    memcpy(v,&mot,4); return 0;
}
static void pont_sans_gcd(void) {
    struct nova_a8_pci f={.ident=0x19108086,.classe=0x06000007};
    struct nova_liste l={0};
    io.Pci.Read=config_pont;
    nova_pont_efi(&l,&io,&f);
    assert(l.pont_efi.magic && l.pont_efi.cap==(1u<<23) && l.pont_efi.ep==0x12001 && l.pont_efi.dmi==0x34001);
    l=(struct nova_liste){0}; modifier_cap=1;
    nova_pont_efi(&l,&io,&f);
    assert(!l.pont_efi.magic && !l.mmio);
    f.classe++; modifier_cap=0;
    nova_pont_efi(&l,&io,&f);
    assert(!l.pont_efi.magic);
}
static void spi_exclu(void) {
    struct nova_a8_pci f={.devfn=0xfd,.ident=0xa0a48086,.classe=0x0c800020};
    struct nova_a8_rapport r={0};
    gBS->GetMemoryMap=carte_bar;
    io.Pci.Read=config_spi; io.GetBarAttributes=attributs;
    forcer_vide=true; somme_fin=0;
    for (mode_spi=0;mode_spi<6;mode_spi++) {
        struct nova_liste l={.limite=100,.titulaire={.racine=&io,.devfn=0xfd},
            .fonctions=&f,.n_fonctions=1};
        struct nova_ressource fenetre={.source=NOVA_CONFIGURATION,.role=NOVA_PRODUITE,
            .hote=0xfd000000,.pci=0xfd000000,.longueur=0x2000000};
        if (mode_spi==3) fenetre.longueur=4096;
        f.classe=mode_spi==5 ? 0x0c800021 : 0x0c800020;
        f.ident=mode_spi==4 ? 0xa0a58086 : 0xa0a48086;
        assert(nova_inscrire(&l,fenetre)); l.racines_fin=l.nombre;
        tours_spi=0;
        bool ok=nova_barres(&r,&io,0,&l);
        assert(ok==(mode_spi<=1));
        if (ok) assert(l.pci==2 && l.derniere.source==NOVA_SPI_FIXE &&
            l.derniere.hote==0xfe010000 && l.derniere.longueur==4096 &&
            (l.entrees[l.nombre-1].commande&2)==(mode_spi==0 ? 2 : 0));
        else {
            if (mode_spi==3) {
                assert(l.route.fenetres==1 && !l.route.productrices && l.route.longueur==4096);
                assert(l.route.hote==fenetre.hote && l.route.pci==fenetre.pci);
            }
            const unsigned causes[]={0,0,10,12,8,15};
            assert(l.pci==1 && r.etape==16 && r.detail==0x10 && l.cause==causes[mode_spi]);
        }
        free(l.entrees); free(l.sortie);
    }
    // Photo TECRA : première fenêtre mesurée, deux autres synthétiques.
    struct nova_a8_pci fs[]={{.ident=0x9a148086,.classe=0x06000001},f};
    fs[1].classe=0x0c800020;
    for (unsigned traduction=0;traduction<2;traduction++) {
        struct nova_liste l={.limite=100,.titulaire={.racine=&io},.fonctions=fs,.n_fonctions=2};
        for (unsigned i=0;i<3;i++) {
            uint64_t b=i ? 0x10000000ull*i : 0x6a000000;
            uint64_t delta=i==2 ? traduction*4096 : 0;
            assert(nova_inscrire(&l,(struct nova_ressource){.source=NOVA_CONFIGURATION,
                .role=NOVA_PRODUITE,.pci=b+delta,.hote=b,.translation=delta,
                .longueur=i ? 4096 : 0x1a420000}));
        }
        l.racines_fin=l.nombre; l.titulaire.devfn=0xfd;
        assert(nova_barres(&r,&io,0,&l)==!traduction);
        if (!traduction) assert(l.nombre==4 && l.derniere.role==NOVA_INDETERMINEE &&
            l.entrees[3].commande==0x402 && l.entrees[3].registre==16 && (l.constats&16));
        free(l.entrees); free(l.sortie);
    }
}
static unsigned variant_gcd, appels_gcd;
static EFI_STATUS EFIAPI descriptor_test(uint64_t adresse,struct nova_gcd *e) {
    appels_gcd++;
    *e=(struct nova_gcd){.base=adresse,.taille=4096,.type=1};
    if (variant_gcd==1 && adresse==4096) return EFI_NOT_FOUND;
    if (variant_gcd==2 && appels_gcd>2) e->attributs=EFI_MEMORY_XP;
    if (variant_gcd==3) e->taille=0;
    if (variant_gcd==4) e->base+=4096;
    if (variant_gcd==5) e->taille=UINT64_MAX;
    return EFI_SUCCESS;
}
static unsigned mode_attr, appels_attr;
static EFI_STATUS EFIAPI permissions(struct nova_attr *p,uint64_t base,uint64_t n,uint64_t *val) {
    assert(p && base==0x75567000 && n==4096);
    appels_attr++;
    *val=mode_attr==1 && appels_attr==2 ? 0 : EFI_MEMORY_XP;
    if (mode_attr==2) *val|=0x40;
    return mode_attr==3 ? EFI_UNSUPPORTED : EFI_SUCCESS;
}
static void permissions_dxe(void) {
    struct nova_attr p={.lire=permissions};
    for (mode_attr=0;mode_attr<4;mode_attr++) {
        appels_attr=0;
        assert(nova_protection_page(&p,p.lire,0x75567858)==(mode_attr==0 ? 10u : 0u));
        assert(appels_attr==(mode_attr==3 ? 1u : 2u));
    }
    assert(!nova_protection_page(&p,p.lire,UINT64_MAX));
}
static void dxe_controle_3(void) {
    EFI_MEMORY_DESCRIPTOR desc[2]={{.PhysicalStart=4096,.NumberOfPages=1,.Type=EfiBootServicesCode}};
    struct nova_carte m={.p=(uint8_t *)desc,.n=sizeof(desc[0]),.pas=sizeof(desc[0])};
    struct nova_liste l={0}; struct nova_a8_rapport r={.etape=18,.detail=3};
    assert(nova_code_dxe(&m,4100,&l,&r));
    assert(!nova_code_dxe(&m,0,&l,&r) && l.cause==17);
    assert(!nova_code_dxe(&m,8192,&l,&r) && l.cause==18);
    desc[0].Attribute=EFI_MEMORY_XP;
    assert(!nova_code_dxe(&m,4100,&l,&r) && l.cause==23 && l.erreur.c==EFI_MEMORY_XP);
    desc[0].Attribute=EFI_MEMORY_RP;
    assert(!nova_code_dxe(&m,4100,&l,&r) && l.cause==22);
    desc[0].Type=EfiBootServicesData; desc[0].Attribute=0;
    assert(!nova_code_dxe(&m,4100,&l,&r) && l.cause==21 && l.erreur.a==4100 &&
           l.erreur.b==EfiBootServicesData && r.statut==0);
    desc[0].Type=EfiRuntimeServicesCode; desc[1]=desc[0]; m.n=sizeof(desc);
    assert(!nova_code_dxe(&m,4100,&l,&r) && l.cause==20);
    desc[1].NumberOfPages=0;
    assert(!nova_code_dxe(&m,4100,&l,&r) && l.cause==19);
    for (variant_gcd=0;variant_gcd<6;variant_gcd++) {
        struct nova_gcd *g=NULL; UINTN n=0; appels_gcd=0;
        bool ok=nova_carte_par_adresse(descriptor_test,8192,&g,&n);
        assert(ok==(variant_gcd==0));
        if (ok) assert(n==2 && g[1].base==4096 && appels_gcd==4);
        else assert(!g && !n);
        free(g);
    }
}
// Le chemin de production doit s'arrêter AVANT l'appel même si la table a
// une signature et un CRC valides. Une tentative de saut vers 0x9123 ferait
// échouer le test hôte au lieu de produire la photographie attendue.
static void table_dxe_msi(void) {
    EFI_GUID guid={0x05ad34ba,0x6f02,0x4214,{0x95,0x2e,0x4d,0xa0,0x39,0x8e,0x2b,0xb9}};
    void *page=NULL;
    assert(!posix_memalign(&page,4096,4096));
    memset(page,0,4096);
    EFI_CONFIGURATION_TABLE *config=page;
    struct nova_dxe *table=(void *)((uint8_t *)page+256);
    config->VendorGuid=guid; config->VendorTable=table;
    table->hdr.Signature=0x565245535f455844ull;
    table->hdr.HeaderSize=sizeof(*table);
    table->get_map=(nova_get_map)(uintptr_t)0x9123;
    uint32_t crc=UINT32_MAX;
    for (size_t i=0;i<sizeof(*table);i++) {
        crc^=((const uint8_t *)table)[i];
        for (unsigned j=0;j<8;j++) crc=(crc&1 ? 0xedb88320u : 0)^(crc>>1);
    }
    table->hdr.CRC32=~crc;
    EFI_MEMORY_DESCRIPTOR desc[]={
        {.Type=EfiBootServicesData,.PhysicalStart=(uintptr_t)page,.NumberOfPages=1},
        {.Type=EfiBootServicesCode,.PhysicalStart=0x9000,.NumberOfPages=1,.Attribute=EFI_MEMORY_XP}};
    struct nova_carte m={.p=(uint8_t *)desc,.n=sizeof(desc),.pas=sizeof(desc[0])};
    EFI_SYSTEM_TABLE st={.ConfigurationTable=config,.NumberOfTableEntries=1};
    gST=&st;
    struct nova_a8_rapport r={.etape=18};
    struct nova_liste l={0};
    assert(nova_ressources_pi(&m,&l,&r)==NOVA_PI_INVALIDE);
    assert(r.detail==3 && !r.statut && !r.pi && l.cause==23 && l.erreur.a==0x9123 &&
           l.erreur.c==EFI_MEMORY_XP && l.table_dxe==(uintptr_t)table && l.motif_local==17);
    assert(!l.deux_codes_donnees);
    // MSI : aucun saut dans les pages de données, même pour le service local.
    table->avant[4]=(void *)(uintptr_t)0x9234;
    table->hdr.CRC32=0; crc=UINT32_MAX;
    for (size_t i=0;i<sizeof(*table);i++) {
        crc^=((const uint8_t *)table)[i];
        for (unsigned j=0;j<8;j++) crc=(crc&1 ? 0xedb88320u : 0)^(crc>>1);
    }
    table->hdr.CRC32=~crc;
    desc[1].Type=EfiBootServicesData; desc[1].Attribute=15;
    assert(nova_ressources_pi(&m,&l,&r)==NOVA_PI_INVALIDE && l.deux_codes_donnees &&
        l.cause==21 && (l.motif_local&255)==21 && !r.pi);
    gST=NULL; free(page);
}
// La base testée est synthétique. Un handle concordant conserve lui aussi
// le refus de route; aucune lecture du BAR ne figure dans cette interface.
static struct nova_dxe *table_spi;
static EFI_MEMORY_DESCRIPTOR desc_spi[2];
static unsigned gcd_mode, gcd_appels;
static EFI_STATUS EFIAPI gcd_allocation(uint64_t base,struct nova_gcd *e) {
    assert(base==0x22000); gcd_appels++;
    *e=(struct nova_gcd){.base=base,.taille=4096,.type=3,.image=table_spi,.appareil=&io};
    if (gcd_mode==1 && gcd_appels==2) e->taille=8192;
    if (gcd_mode==2) return EFI_NOT_FOUND;
    if (gcd_mode==3) e->taille=8192;
    if (gcd_mode==5) e->appareil=NULL;
    return EFI_SUCCESS;
}
static EFI_STATUS EFIAPI carte_spi(UINTN *n,EFI_MEMORY_DESCRIPTOR *m,UINTN *cle,UINTN *pas,UINT32 *rev) {
    (void)cle; (void)rev;
    *pas=sizeof(*m); *n=sizeof(desc_spi);
    if (!m) return EFI_BUFFER_TOO_SMALL;
    memcpy(m,desc_spi,sizeof desc_spi); return EFI_SUCCESS;
}
static void allocation_sans_routage(void) {
    void *page=NULL;
    assert(!posix_memalign(&page,4096,4096)); memset(page,0,4096);
    EFI_CONFIGURATION_TABLE *config=page;
    table_spi=(void *)((uint8_t *)page+256);
    config->VendorGuid=(EFI_GUID){0x05ad34ba,0x6f02,0x4214,{0x95,0x2e,0x4d,0xa0,0x39,0x8e,0x2b,0xb9}};
    config->VendorTable=table_spi; table_spi->hdr.Signature=0x565245535f455844ull;
    table_spi->hdr.HeaderSize=sizeof(*table_spi); table_spi->avant[4]=(void *)gcd_allocation;
    uint32_t crc=UINT32_MAX;
    for (size_t i=0;i<sizeof(*table_spi);i++) {
        crc^=((const uint8_t *)table_spi)[i];
        for (unsigned j=0;j<8;j++) crc=(crc&1 ? 0xedb88320u : 0)^(crc>>1);
    }
    table_spi->hdr.CRC32=~crc;
    EFI_SYSTEM_TABLE st={.ConfigurationTable=config,.NumberOfTableEntries=1};
    gST=&st; gBS->GetMemoryMap=carte_spi;
    desc_spi[0]=(EFI_MEMORY_DESCRIPTOR){.Type=EfiBootServicesData,.PhysicalStart=(uintptr_t)page,.NumberOfPages=1};
    desc_spi[1]=(EFI_MEMORY_DESCRIPTOR){.Type=EfiBootServicesCode,
        .PhysicalStart=(uintptr_t)gcd_allocation & ~4095ull,.NumberOfPages=1};
    for (gcd_mode=1;gcd_mode<=5;gcd_mode++) {
        gcd_appels=0; assert(nova_allocation_spi(0x22000,&io)==gcd_mode && gcd_appels==2);
    }
    desc_spi[1].Type=EfiBootServicesData; gcd_appels=0;
    assert(!nova_allocation_spi(0x22000,&io) && !gcd_appels);
    free(page); gST=NULL;
}
#include "test_normalisation_pci.h"
#include "../collecte-pci/cas-limites.h"
// Le faux pont doit occuper une image disjointe des fonctions DXE,
// indépendamment de l'ordre choisi par l'éditeur de liens Darwin.
#ifdef __APPLE__
#define NOVA_TEST_PONT __attribute__((section("__TEXT,__pont_pi,regular,pure_instructions")))
#else
#define NOVA_TEST_PONT __attribute__((section("pont_pi")))
#endif
NOVA_TEST_PONT
static EFI_STATUS EFIAPI racine_ecam(EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL *p,
    EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL_WIDTH w,UINT64 off,UINTN n,void *out) {
    assert(p && !p->SegmentNumber && w==EfiPciIoWidthUint32 && n==1);
    uint32_t x=0;
    switch(off) {
    case 0:x=0x9a148086;break;
    case 8:x=0x06000001;break;
    case 0x60:x=0xc0000001;break;
    case 0x48:x=0xfedc0001;break;
    case 0xbc:x=(instable && lectures++ ? 0xd0000000 : 0x80000000);break;
    default:break;
    }
    memcpy(out,&x,4);return EFI_SUCCESS;
}
NOVA_TEST_PONT
static EFI_STATUS EFIAPI configuration_pi(EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL *p,void **out) {
    (void)p;(void)out;abort();
}
static void preuve_ecam(void) {
    struct nova_a8_pci h={.ident=0x9a148086,.classe=0x06000001};
    struct nova_liste l={.fonctions=&h,.n_fonctions=1,.pont_efi={.magic=0x31304f524248564eull}};
    EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL root={0};
    root.Pci.Read=racine_ecam;
    assert(nova_route_ecam(&root,&l,0xc0000001,0xfedc0001,0x10000000));
    assert(!nova_route_ecam(&root,&l,0xe0000001,0xfedc0001,0x10000000));
    instable=true;lectures=0;
    assert(!nova_route_ecam(&root,&l,0xc0000001,0xfedc0001,0x10000000));
    instable=false;lectures=0;
    root.SegmentNumber=1;
    assert(!nova_route_ecam(&root,&l,0xc0000001,0xfedc0001,0x10000000));
}
// Fournisseur synthétique. Aucun appel vers un firmware réel.
static struct nova_gcd alloue;
static EFI_LOADED_IMAGE_PROTOCOL charge_pi;
static EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL racine_pi;
static bool sans_image, changement;
static void *operations_pi[4];
static EFI_STATUS EFIAPI protocole_pi(EFI_HANDLE h, EFI_GUID *g, void **p) {
    (void)g;
    if (h==&racine_pi) *p=&racine_pi;
    else if (h==operations_pi) *p=operations_pi;
    else if (h==&charge_pi && !sans_image) *p=&charge_pi;
    else return EFI_UNSUPPORTED;
    return EFI_SUCCESS;
}
static EFI_STATUS EFIAPI descripteur_pi(uint64_t p,struct nova_gcd *v) {
    assert(p==alloue.base || p==alloue.base+alloue.taille-1);
    *v=alloue;
    if (changement && p!=alloue.base) v->appareil=&racine_pi;
    return EFI_SUCCESS;
}
static EFI_STATUS EFIAPI globale_pi(UINTN *n,struct nova_gcd **g) {
    (void)n;(void)g;abort();
}
static void preuve_producteur(void) {
    struct nova_a8_pci h={.ident=0x9a148086,.classe=0x06000001};
    struct nova_liste l={.fonctions=&h,.n_fonctions=1,.racine_unique=&racine_pi,
        .pont_efi={.magic=0x31304f524248564eull}};
    struct nova_dxe d={.get_map=globale_pi};
    d.avant[4]=(void *)descripteur_pi;
    racine_pi.Pci.Read=racine_ecam;
    gBS->HandleProtocol=protocole_pi;
    uintptr_t a=(uintptr_t)descripteur_pi,b=(uintptr_t)globale_pi,c=(uintptr_t)racine_ecam;
    uintptr_t bas=a<b?a:b,fin=(a>b?a:b)+1;
    charge_pi=(EFI_LOADED_IMAGE_PROTOCOL){.Revision=EFI_LOADED_IMAGE_PROTOCOL_REVISION,
        .ImageCodeType=EfiBootServicesCode,.ImageDataType=EfiBootServicesData,
        .ImageBase=(void *)bas,.ImageSize=fin-bas};
    alloue=(struct nova_gcd){.base=0xfedc0000,.taille=0x20000,.type=3,
        .capacites=0xc300000000026001ull,.attributs=1,.image=&charge_pi};
    if (c<bas) bas=c;
    if (c>=fin) fin=c+1;
    uintptr_t cfg=(uintptr_t)configuration_pi;
    if (cfg<bas) bas=cfg;
    if (cfg>=fin) fin=cfg+1;
    bas&=~4095ull;
    // Un même segment synthétique non Runtime contient les objets de test.
    uintptr_t deb=(uintptr_t)&charge_pi,lim=deb+sizeof charge_pi;
    uintptr_t r=(uintptr_t)&racine_pi;
    if (r<deb) deb=r;
    if (r+sizeof racine_pi>lim) lim=r+sizeof racine_pi;
    uintptr_t ops=(uintptr_t)operations_pi;
    if (ops<deb) deb=ops;
    if (ops+sizeof operations_pi>lim) lim=ops+sizeof operations_pi;
    if (deb<bas) bas=deb&~4095ull;
    if (lim>fin) fin=lim;
    EFI_MEMORY_DESCRIPTOR pages[2]={{.Type=EfiBootServicesCode,.PhysicalStart=bas,
        .NumberOfPages=(fin-bas+4095)/4096}};
    struct nova_carte m={(uint8_t *)pages,sizeof pages[0],sizeof pages[0]};
#define CLASSER() nova_titulaire_pi(&m,&l,&alloue,&d,0xc0000001,0xfedc0001)
    assert(CLASSER()==33);
    changement=true;assert(CLASSER()==513);changement=false;
    sans_image=true;assert(CLASSER()==2049);sans_image=false;
    charge_pi.ImageCodeType=EfiRuntimeServicesCode;assert(CLASSER()==257);
    charge_pi.ImageCodeType=EfiBootServicesCode;
    pages[0].Attribute=EFI_MEMORY_RUNTIME;assert(CLASSER()==257);pages[0].Attribute=0;
    pages[1]=pages[0];m.n=sizeof pages;assert(!nova_image_boot(&m,&charge_pi));m.n=m.pas;
    instable=true;lectures=0;assert(CLASSER()==1025);instable=false;lectures=0;
    alloue.appareil=&racine_pi;assert(CLASSER()==3);alloue.appareil=NULL;
    charge_pi.ImageBase=(void *)racine_ecam;
    charge_pi.ImageSize=1;assert(CLASSER()==129);
    racine_pi.ParentHandle=operations_pi;
    charge_pi.ImageBase=(void *)(cfg<c?cfg:c);
    charge_pi.ImageSize=1+(cfg<c?c-cfg:cfg-c);
    racine_pi.Configuration=configuration_pi;
    racine_pi.Mem.Read=racine_ecam;
    for (unsigned i=0;i<4;i++) operations_pi[i]=(void *)racine_ecam;
    assert(CLASSER()==65);
    struct nova_gcd sauve=alloue;
    alloue.base=0x6a000000; alloue.taille=0x1a420000;
    struct nova_entree fenetres[2]={{.titulaire={.racine=l.racine_unique},
        .r={.source=NOVA_CONFIGURATION,.role=NOVA_PRODUITE,.pci=alloue.base,
            .hote=alloue.base,.longueur=alloue.taille}}};
    l.entrees=fenetres; l.nombre=l.racines_fin=1;
    assert(CLASSER()==4097);
    changement=true; assert(CLASSER()!=4097); changement=false;
    fenetres[1]=fenetres[0]; l.nombre=l.racines_fin=2;
    assert(CLASSER()==513);
    l.nombre=l.racines_fin=0; l.entrees=NULL; alloue=sauve;
    operations_pi[3]=NULL;
    assert(CLASSER()==129);
#undef CLASSER
}
int main(void) {
    preuve_ecam();
    preuve_producteur();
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
    struct nova_liste observations={0};
    refuse=0x48;nova_hote(r,&enfant,&guid,&observations);assert(r->hote==5 && r->pcie==0xe0000001);
    refuse=0x64;nova_hote(r,&enfant,&guid,&observations);assert(r->hote==2);
    refuse=0;instable=true;nova_hote(r,&enfant,&guid,&observations);assert(r->hote==3);
    r->pci[0].ident=0x12345678;nova_hote(r,&enfant,&guid,&observations);assert(r->hote==1);
    barres_mixtes(r);
    pont_sans_gcd();
    spi_exclu();
    permissions_dxe();
    dxe_controle_3();
    table_dxe_msi();
    allocation_sans_routage();
    free(r);
}
