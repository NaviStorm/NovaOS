/* MIT — injection locale au processus de qualification, jamais liée à OD. */
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static size_t received, shortened, interrupted, rejected;
typedef ssize_t (*reader)(int, void *, size_t);
extern ssize_t __read_nocancel(int, void *, size_t);
extern ssize_t read_nocancel(int, void *, size_t) __asm("_read$NOCANCEL");
static ssize_t inject(reader original, int fd, void *bytes, size_t length) {
    const char *mode = getenv("OD_TEST_READ_MODE");
    if (fd == 0 && mode && length) {
        if (!strcmp(mode, "eintr") && !interrupted) { interrupted++; errno=EINTR; return -1; }
        if (!strcmp(mode, "fail")) {
            if (received >= 128) { rejected++; errno=EIO; return -1; }
            if (length > 128-received) length=128-received;
        }
        if (!strcmp(mode, "short") && length > 7) { length=7; shortened++; }
    }
    ssize_t n=original(fd,bytes,length);
    if (fd == 0 && n > 0) received+=(size_t)n;
    return n;
}
static ssize_t wrapped(int fd, void *p, size_t n) { return inject(read,fd,p,n); }
static ssize_t internal(int fd, void *p, size_t n) { return inject(__read_nocancel,fd,p,n); }
static ssize_t nocancel(int fd, void *p, size_t n) { return inject(read_nocancel,fd,p,n); }
__attribute__((used)) static struct { const void *replacement; const void *original; }
interposition[] __attribute__((section("__DATA,__interpose"))) = {
    {(const void *)wrapped,(const void *)read},
    {(const void *)internal,(const void *)__read_nocancel},
    {(const void *)nocancel,(const void *)read_nocancel}
};
__attribute__((destructor)) static void evidence(void) {
    const char *path=getenv("OD_TEST_READ_TRACE"); if (!path) return;
    FILE *f=fopen(path,"w");
    if (f) { fprintf(f,"%zu %zu %zu %zu\n",received,shortened,interrupted,rejected); fclose(f); }
}
