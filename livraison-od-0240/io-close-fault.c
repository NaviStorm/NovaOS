/* MIT — défaut de fermeture limité au processus de qualification. */
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static unsigned failures, observed[256];
static void evidence(void);
typedef ssize_t (*reader)(int, void *, size_t);
typedef int (*closer)(int);
extern ssize_t __read_nocancel(int, void *, size_t);
extern ssize_t read_nocancel(int, void *, size_t) __asm("_read$NOCANCEL");
extern int __close_nocancel(int);
extern int close_nocancel(int) __asm("_close$NOCANCEL");
static ssize_t reading(reader original,int fd,void *p,size_t n) {
    ssize_t result=original(fd,p,n);
    if (fd>=0 && fd<256 && result>0) observed[fd]=1;
    return result;
}
static int closing(closer original,int fd) {
    const char *mode=getenv("OD_TEST_CLOSE_MODE");
    char path[1024];
    const char *target=getenv("OD_TEST_CLOSE_FILE");
    int target_match=fd>=3 && target && fcntl(fd,F_GETPATH,path)==0 && !strcmp(path,target);
    int selected=target_match || mode && ((!strcmp(mode,"stdout") && fd==1) || (!strcmp(mode,"stderr") && fd==2) ||
        (!strcmp(mode,"stdin") && fd==0 && observed[0]) ||
        (!strcmp(mode,"file") && fd>=3 && fd<256 && observed[fd]));
    int result=original(fd);
    if (selected && !failures && result==0) { failures++; evidence(); errno=EIO; return -1; }
    return result;
}
static ssize_t read_public(int f,void *p,size_t n){return reading(read,f,p,n);}
static ssize_t read_internal(int f,void *p,size_t n){return reading(__read_nocancel,f,p,n);}
static ssize_t read_nc(int f,void *p,size_t n){return reading(read_nocancel,f,p,n);}
static int close_public(int f){return closing(close,f);}
static int close_internal(int f){return closing(__close_nocancel,f);}
static int close_nc(int f){return closing(close_nocancel,f);}
__attribute__((used)) static struct { const void *replacement; const void *original; }
interposition[] __attribute__((section("__DATA,__interpose"))) = {
    {(const void *)read_public,(const void *)read},
    {(const void *)read_internal,(const void *)__read_nocancel},
    {(const void *)read_nc,(const void *)read_nocancel},
    {(const void *)close_public,(const void *)close},
    {(const void *)close_internal,(const void *)__close_nocancel},
    {(const void *)close_nc,(const void *)close_nocancel}
};
__attribute__((destructor)) static void evidence(void) {
    const char *path=getenv("OD_TEST_CLOSE_TRACE"); if (!path) return;
    FILE *f=fopen(path,"w"); if (f) { fprintf(f,"%u\n",failures); fclose(f); }
}
