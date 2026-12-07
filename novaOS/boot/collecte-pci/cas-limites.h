// SPDX-License-Identifier: MIT
// Exécuté sur hôte et dans le témoin Q35 distinct, jamais dans l’image livrée.
static bool nova_fixtures_collecte(void) {
    struct nova_trace t={0};
    uint8_t d[48]={0x8a,43,0,0,0,0};
    uint64_t base=0x180000000ull,len=4096,fin=base+len-1;
    memcpy(d+14,&base,8);memcpy(d+22,&fin,8);memcpy(d+38,&len,8);
    d[46]=0x79;
    nova_octets(&t,d,45,false);
    bool ok=t.n==19 && t.p[0]==6 && t.p[1]==1 && !memcmp(t.p+16,d,3);
    size_t off=t.n;
    nova_octets(&t,d,48,false);
    ok=ok && t.n==off+80 && t.p[off]==4 && !t.p[off+1] && !memcmp(t.p+off+16,d,46);
    off=t.n;
    nova_octets(&t,d+46,2,false);
    ok=ok && t.n==off+18 && t.p[off]==5 && t.p[off+1]==8;
    off=t.n;
    uint64_t invalide=UINT64_MAX-8;
    memcpy(d+14,&invalide,8);
    nova_octets(&t,d,48,false);
    ok=ok && t.p[off]==4 && t.p[off+1]==5 && !memcmp(t.p+off+16,d,46);
    off=t.n;
    d[0]=0x8f;
    nova_octets(&t,d,48,true);
    ok=ok && t.n==off+19 && t.p[off]==6 && t.p[off+1]==2;
    nova_note(&t,3,0,4,EFI_DEVICE_ERROR,NULL,0);
    uint64_t statut=0; memcpy(&statut,t.p+t.n-8,8);
    ok=ok && statut==EFI_DEVICE_ERROR;
    off=t.n;
    nova_note(&t,4,0,0,0,NULL,SIZE_MAX);
    ok=ok && t.plein && t.n==off;
    if(t.p) gBS->FreePool(t.p);
    return ok;
}
