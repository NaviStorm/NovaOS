#include <fcntl.h>
#include <string_view>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

class Input {
public:
    explicit Input(const char *path) : fd(openat(AT_FDCWD, path, O_RDONLY)) {}
    ~Input() { if (fd >= 0) close(fd); }
    Input(const Input &) = delete;
    Input &operator=(const Input &) = delete;
    int fd;
};

int main(int argc, char **argv) {
    if (argc != 2) return 1;
    Input source(argv[1]);
    if (source.fd < 0) return 2;
    struct stat attributes{};
    if (fstat(source.fd, &attributes) || attributes.st_size != 4) return 3;
    char prefix[2];
    if (pread(source.fd, prefix, sizeof(prefix), 0) != 2 ||
        std::string_view(prefix, 2) != "NO") return 4;
    void *page = mmap(nullptr, 4, PROT_READ, MAP_PRIVATE, source.fd, 0);
    if (page == MAP_FAILED) return 5;
    bool matches = std::string_view(static_cast<const char *>(page), 4) == "NOVA";
    return munmap(page, 4) == 0 && matches ? 0 : 6;
}
