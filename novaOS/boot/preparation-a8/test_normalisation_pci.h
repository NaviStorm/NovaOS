// SPDX-License-Identifier: MIT
// Descripteurs construits pour ces tests. Aucun octet issu des deux firmwares.
static void qword(uint8_t *d,unsigned pos,uint64_t v) { memcpy(d+pos,&v,8); }
static void fenetre_sans_allocation(void) {
    uint8_t d[48]={0x8a,43,0,0,0,0};
    struct nova_ressource r;
    size_t pas=0;
    struct nova_liste l={.limite=16};
    d[46]=0x79;
    for (unsigned w=32;w<=64;w+=32) {
        qword(d,6,w);
        for (unsigned a=0;a<=6;a+=6) {
            d[5]=a;
            assert(!nova_normaliser(d,46,NOVA_CONFIGURATION,&r,&pas) && pas==46);
            assert(r.role==NOVA_FENETRE_VIDE && nova_inscrire(&l,r) && !l.nombre && !l.pci);
            assert(!nova_fenetres(d,sizeof d,&l,true) && l.cause==8);
            for (size_t n=0;n<46;n++) assert(nova_normaliser(d,n,NOVA_CONFIGURATION,&r,&pas));
            assert(nova_normaliser(d,46,NOVA_BAR,&r,&pas));
            assert(nova_normaliser(d,46,NOVA_PRS,&r,&pas));
            assert(nova_normaliser(d,46,NOVA_CRS,&r,&pas));
        }
    }
    for (unsigned off=14;off<=30;off+=8) {
        qword(d,off,1); assert(nova_normaliser(d,46,NOVA_CONFIGURATION,&r,&pas));
        qword(d,off,0);
    }
    d[5]=1;assert(nova_normaliser(d,46,NOVA_CONFIGURATION,&r,&pas));
    d[5]=0;d[4]=1;assert(nova_normaliser(d,46,NOVA_CONFIGURATION,&r,&pas));
    d[4]=0;d[3]=1;assert(nova_normaliser(d,46,NOVA_CONFIGURATION,&r,&pas));
}
static void cas_normalisation(void) {
    fenetre_sans_allocation();
    uint8_t d[58]={0x8a,43,0,0,0,6};
    struct nova_ressource r;
    size_t pas;
    qword(d,6,64); qword(d,14,0x140000000); qword(d,22,0x14fffffff); qword(d,38,1u<<28);
    assert(!nova_normaliser(d,46,NOVA_BAR,&r,&pas) && pas==46 && r.role==NOVA_ATTRIBUEE);
    assert(r.hote==0x140000000 && r.pci==r.hote && r.granularite==64 && r.attributs==6);
    for (size_t t=0;t<46;t++) assert(nova_normaliser(d,t,NOVA_BAR,&r,&pas));
    qword(d,22,0xfff); assert(!nova_normaliser(d,46,NOVA_BAR,&r,&pas));
    qword(d,22,0x1234); assert(nova_normaliser(d,46,NOVA_BAR,&r,&pas)==6);
    qword(d,22,0xfff); qword(d,6,48); assert(nova_normaliser(d,46,NOVA_BAR,&r,&pas)==6);
    qword(d,6,32); qword(d,14,0); assert(!nova_normaliser(d,46,NOVA_BAR,&r,&pas) && r.role==NOVA_NON_ATTRIBUEE);
    qword(d,14,UINT64_MAX-4095); assert(nova_normaliser(d,46,NOVA_BAR,&r,&pas)==5);
    qword(d,14,0x80000000); qword(d,22,0x8fffffff); qword(d,30,0xffffffffc0000000ull);
    assert(!nova_normaliser(d,46,NOVA_CONFIGURATION,&r,&pas) && r.pci==0x40000000 && r.hote==0x80000000);
    struct nova_liste l={.limite=64,.titulaire={.racine=&io}};
    assert(nova_inscrire(&l,r)); l.racines_fin=l.nombre;
    uint64_t host=0,offset=0;
    assert(nova_route_hote(&l,0x40001000,4096,&host,&offset) && host==0x80001000 && offset==r.translation);
    assert(!nova_route_hote(&l,0x4ffff000,8192,&host,&offset));
    assert(!nova_route_hote(&l,0x90000000,4096,&host,&offset));
    qword(d,38,1u<<20); qword(d,22,0x800fffff);
    assert(!nova_normaliser(d,46,NOVA_BAR,&r,&pas) && r.pci==0x40000000);
    struct nova_ressource pont=r;
    pont.role=NOVA_PRODUITE; pont.source=NOVA_PONT;
    const struct nova_a8_pci ponts[]={
        {.header=1,.bus=0,.primaire=0,.secondaire=2,.dernier=4},
        {.header=1,.bus=2,.primaire=2,.secondaire=3,.dernier=3},
        {.header=1,.bus=1,.primaire=1,.secondaire=3,.dernier=3}};
    l.fonctions=ponts; l.n_fonctions=2;
    l.titulaire.secondaire=2; l.titulaire.dernier=4;
    assert(nova_inscrire(&l,pont));
    l.titulaire.bus=3; l.titulaire.devfn=8;
    assert(nova_inscrire(&l,r) && l.constats==2);
    l.titulaire.devfn=16;
    assert(nova_inscrire(&l,r) && l.constats==6 && l.pci==4);
    assert(nova_parent(&l,&l.entrees[1],&l.entrees[2]));
    l.n_fonctions=3;assert(!nova_parent(&l,&l.entrees[1],&l.entrees[2]));
    l.titulaire.racine=NULL;
    assert(!nova_parent(&l,&l.entrees[1],&(struct nova_entree){.r=r,.titulaire=l.titulaire}));
    qword(d,30,0); qword(d,38,4096); d[4]=12;
    assert(nova_normaliser(d,46,NOVA_CONFIGURATION,&r,&pas)==5 && r.role==NOVA_CONTRADICTOIRE);
    d[4]=0; assert(!nova_normaliser(d,46,NOVA_CONFIGURATION,&r,&pas) && r.role==NOVA_INDETERMINEE);
    assert(nova_inscrire(&l,r) && nova_u64(l.sortie+16*4+8)==(1u<<20));
    qword(d,38,0); assert(nova_normaliser(d,46,NOVA_CONFIGURATION,&r,&pas)==5);
    qword(d,22,UINT64_MAX); assert(nova_normaliser(d,46,NOVA_CONFIGURATION,&r,&pas)==5);
    d[4]=2; assert(nova_normaliser(d,46,NOVA_CONFIGURATION,&r,&pas)==4);
    d[4]=0; d[0]=0x91; assert(nova_normaliser(d,46,NOVA_CONFIGURATION,&r,&pas)==2);
    memset(d,0,sizeof d); d[0]=0x8b;d[1]=53;d[4]=13;d[6]=1;
    qword(d,16,0x80000);qword(d,24,0x80fff);qword(d,40,4096);
    assert(!nova_normaliser(d,56,NOVA_CRS,&r,&pas) && pas==56 && r.role==NOVA_CONSOMMEE);
    d[4]=12; qword(d,32,0x100000);
    assert(!nova_normaliser(d,56,NOVA_CRS,&r,&pas) && r.role==NOVA_PRODUITE &&
           r.hote==0x180000 && r.pci==0x80000);
    assert(nova_normaliser(d,56,NOVA_CONFIGURATION,&r,&pas)==4);
    d[6]=2;assert(nova_normaliser(d,56,NOVA_CRS,&r,&pas)==4);
    memset(d,0,sizeof d); d[0]=0x81;d[1]=9;d[4]=8;d[6]=16;d[10]=2;
    assert(!nova_normaliser(d,12,NOVA_CRS,&r,&pas) && r.hote==2048 && r.longueur==2560 && r.granularite==65536);
    memset(d,0,sizeof d); d[0]=0x85;d[1]=17;d[6]=1;d[10]=2;d[17]=16;
    assert(!nova_normaliser(d,20,NOVA_CRS,&r,&pas) && r.hote==65536 && r.longueur==65536+4096);
    memset(d,0,sizeof d); d[0]=0x86;d[1]=9;d[6]=4;d[9]=16;
    assert(!nova_normaliser(d,12,NOVA_CRS,&r,&pas) && r.hote==262144 && r.longueur==4096);
    memset(d,0,sizeof d);d[0]=0x87;d[1]=23;d[12]=1;d[16]=1;d[14]=255;d[23]=1;
    assert(!nova_normaliser(d,26,NOVA_CONFIGURATION,&r,&pas) && r.role==NOVA_INDETERMINEE &&
           r.longueur==256 && r.hote==65536);
    d[4]=12;assert(!nova_normaliser(d,26,NOVA_CRS,&r,&pas) && r.role==NOVA_RESERVEE);
    d[4]=0; d[6]=15; d[22]=32; d[23]=0;
    assert(!nova_normaliser(d,26,NOVA_PRS,&r,&pas) && r.role==NOVA_ALLOCATION);
    d[22]=33;assert(nova_normaliser(d,26,NOVA_PRS,&r,&pas)==5);
    d[6]=20;assert(nova_normaliser(d,26,NOVA_PRS,&r,&pas)==6);
    d[6]=15; d[22]=0;assert(!nova_normaliser(d,26,NOVA_PRS,&r,&pas) && r.longueur==256);
    d[4]=12;assert(nova_normaliser(d,26,NOVA_PRS,&r,&pas)==5);
    d[4]=0; d[6]=0xff; d[14]=7;
    assert(nova_normaliser(d,26,NOVA_PRS,&r,&pas)==5); // aucune unité alignée ne tient
    d[6]=0; d[4]=12; d[22]=8;
    assert(!nova_normaliser(d,26,NOVA_PRS,&r,&pas) && r.role==NOVA_ALLOCATION);
    free(l.entrees);free(l.sortie);
}
