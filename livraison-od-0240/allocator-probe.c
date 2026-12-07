/* MIT — témoin d'initialisation des nouvelles allocations de 32 octets. */
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
static void fill(void *p, size_t n) {
    if (p && n == 32 && getenv("OD_ALLOC_FILL")) {
        memset(p, 0xa5, n);
        const char *path = getenv("OD_ALLOC_TRACE");
        if (path) { int fd = open(path, O_WRONLY | O_CREAT | O_APPEND, 0600); if (fd >= 0) { write(fd, "32\n", 3); close(fd); } }
    }
}
static void *probe_malloc(size_t n) { void *p = malloc(n); fill(p,n); return p; }
static void *probe_realloc(void *old, size_t n) { void *p = realloc(old,n); if (!old) fill(p,n); return p; }
__attribute__((used)) static struct { const void *replacement; const void *original; }
interposition[] __attribute__((section("__DATA,__interpose"))) = {
    { (const void *)probe_malloc, (const void *)malloc },
    { (const void *)probe_realloc, (const void *)realloc }
};
