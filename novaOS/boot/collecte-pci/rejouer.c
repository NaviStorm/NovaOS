// SPDX-License-Identifier: MIT
// Rejoue sur stdin les descripteurs de NVPCID01 avec le normaliseur livré.
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "../preparation-a8/normalisation_pci.h"

int main(void) {
    unsigned char hdr[16], data[136];
    if (fread(hdr,1,16,stdin)!=16 || memcmp(hdr,"NVPCID01",8)!=0) return 2;
    uint64_t taille=nova_entier(hdr+8,4);
    if (taille<16 || taille>1048592 || nova_entier(hdr+12,4)) return 2;
    bool racine=false, attendu=false, initial=false;
    unsigned somme=0, premier=0, vise=0, listes=0, descripteurs=0, reprises=0;
    for (uint64_t pos=16;pos<taille;) {
        if (taille-pos<16 || fread(hdr,1,16,stdin)!=16) return 2;
        uint64_t n=nova_entier(hdr+4,4);
        pos+=16;
        if (n>sizeof data || n>taille-pos || fread(data,1,n,stdin)!=n) return 2;
        pos+=n;
        unsigned type=hdr[0],cause=hdr[1];
        if (type==3 || type==11) {
            racine=type==11 ? nova_entier(hdr+2,2)!=0 : cause!=0;
            somme=0; premier=0; attendu=false; initial=type==11; vise=cause;
        } else if (type==4) {
            struct nova_ressource r;
            size_t pas=0;
            unsigned v=nova_normaliser(data,n,racine?NOVA_CONFIGURATION:NOVA_BAR,&r,&pas);
            if (v!=cause || pas!=n) return 3;
            if (v && !premier) premier=v;
            if (!v && r.espace==(racine?2:0)) attendu=true;
            for (size_t i=0;i<n;i++) somme+=data[i];
            descripteurs++;
        } else if (type==5) {
            if (n!=2 || data[0]!=0x79) return 2;
            unsigned v=data[1] && ((somme+0x79+data[1])&255) ? 9 : attendu ? 0 : 8;
            if (v!=cause) return 3;
            if (initial) {
                if ((premier?premier:v)!=vise) return 3;
                reprises++; initial=false;
            }
            listes++;
        } else if (type==6 && initial) {
            // Les octets restés hors de la borne de lecture ne sont pas reconstituables.
            fprintf(stderr,"Liste initiale partielle, cause %u\n",cause);
            return 4;
        }
    }
    if (initial || fgetc(stdin)!=EOF || !listes) return 2;
    printf("%u listes, %u descripteurs, %u refus initiaux reproduits\n",listes,descripteurs,reprises);
    return 0;
}
