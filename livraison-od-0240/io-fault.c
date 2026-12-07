/* MIT — injection locale aux processus du banc, jamais liée à OD livré. */
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static size_t transmitted, shortened, rejected;
static void evidence(void);
typedef ssize_t (*writer)(int, const void *, size_t);
extern ssize_t __write_nocancel(int, const void *, size_t);
extern ssize_t write_nocancel(int, const void *, size_t) __asm("_write$NOCANCEL");
static ssize_t fault_common(writer original, int fd, const void *bytes, size_t length) {
    const char *mode = getenv("OD_TEST_WRITE_MODE");
    if (fd == STDOUT_FILENO && mode) {
        if (!strcmp(mode, "eintr") && !rejected) { shortened++; rejected++; evidence(); errno=EINTR; return -1; }
        if (!strcmp(mode, "fail")) {
            if (transmitted >= 512) { rejected++; evidence(); errno = ENOSPC; return -1; }
            if (length > 512 - transmitted) length = 512 - transmitted;
        }
        if (length > 7) { length = 7; shortened++; }
    }
    ssize_t result = original(fd, bytes, length);
    if (fd == STDOUT_FILENO && result > 0) transmitted += (size_t)result;
    return result;
}
static ssize_t fault_write(int fd, const void *p, size_t n) { return fault_common(write, fd, p, n); }
static ssize_t fault_internal(int fd, const void *p, size_t n) { return fault_common(__write_nocancel, fd, p, n); }
static ssize_t fault_nocancel(int fd, const void *p, size_t n) { return fault_common(write_nocancel, fd, p, n); }
__attribute__((used)) static struct { const void *replacement; const void *original; }
interposition[] __attribute__((section("__DATA,__interpose"))) = {
    { (const void *)fault_write, (const void *)write },
    { (const void *)fault_internal, (const void *)__write_nocancel },
    { (const void *)fault_nocancel, (const void *)write_nocancel }
};
__attribute__((destructor)) static void evidence(void) {
    const char *path = getenv("OD_TEST_WRITE_TRACE");
    if (!path) return;
    FILE *file = fopen(path, "w");
    if (file) { fprintf(file, "%zu %zu %zu\n", transmitted, shortened, rejected); fclose(file); }
}
