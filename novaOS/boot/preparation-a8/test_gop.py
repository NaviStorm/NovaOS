"""Tester les fonctions C du chargeur reconstruit avec des protocoles EFI synthétiques."""
from pathlib import Path
import argparse
import subprocess

HERE=Path(__file__).resolve().parent
PRELUDE=r"""
#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <efi.h>
#include <lib/fb.h>
static EFI_BOOT_SERVICES bs, *gBS=&bs;
static unsigned allumages, pools;
static void *ext_mem_alloc(size_t n) {void *p=calloc(1,n); assert(p); return p;}
static void pmm_free(void *p,size_t n) {(void)n;free(p);}
static void fb_test(struct fb_info *m) {
    assert(m->framebuffer_addr && m->framebuffer_bpp==32); allumages++;
}
#define fb_clear fb_test
#define printv(...) ((void)0)
"""
TEST=r"""
static struct {
    EFI_GRAPHICS_OUTPUT_PROTOCOL g;
    EFI_GRAPHICS_OUTPUT_PROTOCOL_MODE mode;
    EFI_GRAPHICS_OUTPUT_MODE_INFORMATION modes[4];
    EFI_EDID_ACTIVE_PROTOCOL edid;
    uint8_t raw[256];
    bool refuser_grand, tronquer;
} sim;
static EFI_STATUS EFIAPI liberer(void *p) {assert(p && pools);pools--;free(p);return 0;}
static EFI_STATUS EFIAPI query(EFI_GRAPHICS_OUTPUT_PROTOCOL *g,UINT32 i,UINTN *n,
                               EFI_GRAPHICS_OUTPUT_MODE_INFORMATION **out) {
    assert(g==&sim.g && i<4); *n=sizeof(**out);
    *out=malloc(*n); assert(*out); **out=sim.modes[i];pools++;return 0;
}
static EFI_STATUS EFIAPI set(EFI_GRAPHICS_OUTPUT_PROTOCOL *g,UINT32 i) {
    assert(g==&sim.g && i<4);
    if (sim.refuser_grand && i==2) return EFI_DEVICE_ERROR;
    sim.mode.Mode=i;sim.mode.Info=sim.modes+i; sim.mode.SizeOfInfo=sizeof(sim.modes[i]);
    sim.mode.FrameBufferBase=0x10000000;
    sim.mode.FrameBufferSize=(i==2 && sim.tronquer) ? 4096 :
        (UINTN)sim.modes[i].PixelsPerScanLine*4*sim.modes[i].VerticalResolution;
    return 0;
}
static EFI_STATUS EFIAPI handles(EFI_LOCATE_SEARCH_TYPE t, EFI_GUID *guid, void *key, UINTN *n,
                                 EFI_HANDLE *list) {
    (void)t;(void)guid;(void)key;assert(*n>=sizeof(*list));
    *n=sizeof(*list);*list=&sim;return 0;
}
static EFI_STATUS EFIAPI protocole(EFI_HANDLE h,EFI_GUID *g,void **p) {
    EFI_GUID gop=EFI_GRAPHICS_OUTPUT_PROTOCOL_GUID, edid=EFI_EDID_ACTIVE_PROTOCOL_GUID;
    assert(h==&sim);
    if (!memcmp(g,&gop,sizeof gop)) {*p=&sim.g;return 0;}
    assert(!memcmp(g,&edid,sizeof edid));
    if (!sim.edid.SizeOfEdid) return EFI_NOT_FOUND;
    *p=&sim.edid;return 0;
}
static void init(void) {
    memset(&sim,0,sizeof sim);
    sim.g.Mode=&sim.mode;sim.g.QueryMode=query;sim.g.SetMode=set;sim.mode.MaxMode=4;
    unsigned w[]={640,1366,1920,4096},h[]={480,768,1080,2160};
    for (unsigned i=0;i<4;i++) {
        sim.modes[i].HorizontalResolution=w[i];sim.modes[i].VerticalResolution=h[i];
        sim.modes[i].PixelsPerScanLine=w[i]+7;
        sim.modes[i].PixelFormat=i==3 ? PixelBltOnly :
            i==1 ? PixelRedGreenBlueReserved8BitPerColor : PixelBlueGreenRedReserved8BitPerColor;
    }
    set(&sim.g,0);sim.edid.Edid=sim.raw;
    bs.LocateHandle=handles;bs.HandleProtocol=protocole;bs.FreePool=liberer;
}
static void verifier(unsigned mode) {
    struct fb_info *fb=NULL;size_t n=0;unsigned avant=allumages;
    init_gop(&fb,&n,0,0,0);
    assert(n==1 && fb && sim.mode.Mode==mode && allumages==avant+1 && pools==0);
    assert(fb->framebuffer_width==sim.modes[mode].HorizontalResolution);
    assert(fb->framebuffer_pitch==(uint64_t)sim.modes[mode].PixelsPerScanLine*4);
    free(fb->mode_list);free(fb->edid);free(fb);
}
static void edid(void) {
    sim.edid.SizeOfEdid=sizeof sim.raw;
    uint8_t *e=sim.raw;
    memset(e+1,255,6);e[18]=1;e[19]=4;e[24]=2;e[54]=1;
    e[56]=1366&255;e[58]=(1366>>8)<<4;e[59]=0;e[61]=0x30;e[126]=1;
    for (unsigned i=0;i<127;i++) e[127]-=e[i];
}
int main(void) {
    init();verifier(2);
    init();edid();verifier(1);
    init();edid();sim.raw[200]++;verifier(2);
    init();edid();sim.edid.SizeOfEdid=128;verifier(2);
    init();edid();sim.raw[54]=0;sim.raw[127]++;verifier(2);
    init();sim.refuser_grand=true;verifier(0);
    init();sim.tronquer=true;verifier(0);
    init();sim.modes[2].PixelsPerScanLine=1;verifier(1);
}
"""

def tester(limine, out):
    edid=(limine/"common/drivers/edid.c").read_text().split("#if defined (UEFI)",1)[1]
    edid=edid[edid.index("struct edid_info_struct *get_edid_info("):edid.rindex("#endif")]
    gop=(limine/"common/drivers/gop.c").read_text()
    gop=gop[gop.index("static uint16_t linear_masks"):gop.rindex("#endif")]
    for arch in ("arm64","x86_64"):
        exe=out/f"gop-{arch}"
        subprocess.run(["clang","-arch",arch,"-O2","-std=c11","-DUEFI","-fshort-wchar",
                        "-I"+str(limine/"picoefi/inc"),"-I"+str(limine/"common"),
                        "-x","c","-","-o",exe],input=PRELUDE+edid+gop+TEST,text=True,check=True)
        subprocess.run(["/usr/bin/arch","-"+arch,exe],check=True)
        print(arch,"8 scénarios GOP/EDID OK")

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("limine",type=Path)
    cli.add_argument("sortie",type=Path)
    args=cli.parse_args()
    tester(args.limine,args.sortie)
