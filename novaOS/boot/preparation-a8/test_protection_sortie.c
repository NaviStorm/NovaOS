// SPDX-License-Identifier: MIT
// Tables simulées. Aucun registre ni privilège CPU.
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdio.h>
#define VMM_FLAG_WRITE 2ULL
#define VMM_FLAG_NOEXEC (1ULL<<63)
#define MEM_RANGE_W 2
#define MEM_RANGE_X 1
enum { Size4KiB };
typedef struct {int levels; void *top_level;} pagemap_t;
struct mem_range {uint64_t base,length,permissions;};
static _Alignas(4096) uint64_t tables[5][512];
static uint64_t faute;
static void map_page(pagemap_t p,uint64_t va,uint64_t pa,uint64_t droits,int taille){
    assert(taille==Size4KiB);
    for(int n=p.levels-1;n>0;n--)
        tables[n][(va>>(12+9*n))&511]=(uintptr_t)tables[n-1]|3;
    tables[0][(va>>12)&511]=(pa|droits|1)^faute;
}
#include "protection_sortie.h"
int main(void){
    const uint64_t h=0xffff800000000000ULL,v=0xffffffff80000000ULL;
    struct mem_range r[]={{v,4097,MEM_RANGE_X},{v+8192,1,MEM_RANGE_W}};
    for(int n=4;n<=5;n++){
        pagemap_t p={n,tables[n-1]};
        memset(tables,0,sizeof tables);
        faute=0;
        assert(nova_proteger(p,h,4096,v,r,2,0x4000,4096));
        assert(tables[0][2]==(VMM_FLAG_NOEXEC|8192|1));
        assert(tables[0][3]==(VMM_FLAG_NOEXEC|12288|3));
        assert(tables[0][4]==(VMM_FLAG_NOEXEC|16384|1));
        assert(!nova_proteger(p,h,4096,v,r,2,0x3000,4096));
        r[0].permissions|=MEM_RANGE_W;
        assert(!nova_proteger(p,h,4096,v,r,2,0x4000,4096));
        r[0].permissions=MEM_RANGE_X;
        assert(!nova_proteger(p,h,4096,v,r,2,UINT64_MAX-4095,4096));
        uint64_t erreurs[]={1,2,4,8,16,128,4096,VMM_FLAG_NOEXEC};
        for(size_t i=0;i<sizeof erreurs/sizeof *erreurs;i++){
            faute=erreurs[i];
            assert(!nova_proteger(p,h,4096,v,r,2,0x4000,4096));
        }
    }
    puts("HHDM 4/5 niveaux, NX, RO, W+X, collision, debordement et 8 corruptions OK");
}
