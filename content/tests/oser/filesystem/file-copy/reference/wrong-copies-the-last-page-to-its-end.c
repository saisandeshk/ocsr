#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

/* One write may take only a part. */
static bool write_all(int fd, const char *bytes, size_t n)
{
    while (n > 0) {
        const ssize_t done = write(fd, bytes, n);
        if (done < 0 && errno == EINTR)
            continue;
        if (done <= 0)
            return false;
        bytes += done;
        n -= (size_t)done;
    }
    return true;
}

static bool through_a_buffer(int in, int out)
{
    char buffer[65536];
    for (;;) {
        const ssize_t n = read(in, buffer, sizeof buffer);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            return n == 0;
        if (!write_all(out, buffer, (size_t)n))
            return false;
    }
}

static bool through_a_mapping(int in, int out)
{
    struct stat about;
    if (fstat(in, &about) < 0 || !S_ISREG(about.st_mode))
        return false;
    const size_t size = (size_t)about.st_size;
    if (size == 0)
        return true; /* a mapping of no bytes is an error */
    char *bytes = mmap(NULL, size, PROT_READ, MAP_PRIVATE, in, 0);
    if (bytes == MAP_FAILED)
        return false;
    /* The last page is longer than the file, and filled with zeros. They do not belong to the copy. */
    const bool ok = write_all(out, bytes, (size + 4095) / 4096 * 4096);
    munmap(bytes, size);
    return ok;
}

static bool copy(const char *from, const char *to, bool (*through)(int in, int out))
{
    const int in = open(from, O_RDONLY | O_CLOEXEC);
    if (in < 0)
        return false;
    const int out = open(to, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0666);
    if (out < 0) {
        close(in);
        return false; /* what is there is not ours, so nothing is removed */
    }
    bool ok = through(in, out);
    ok = close(out) == 0 && ok; /* some file systems tell only now that the disk is full */
    close(in);
    if (!ok)
        unlink(to);
    return ok;
}

bool copy_buffered(const char *from, const char *to)
{
    return copy(from, to, through_a_buffer);
}

bool copy_mapped(const char *from, const char *to)
{
    return copy(from, to, through_a_mapping);
}

static bool same(const char *a, const char *b)
{
    FILE *x = fopen(a, "rb"), *y = fopen(b, "rb");
    bool equal = x && y;
    for (int c = 0; equal && c != EOF;) {
        c = getc(x);
        equal = c == getc(y);
    }
    if (x)
        fclose(x);
    if (y)
        fclose(y);
    return equal;
}

int main(int argc, char **argv)
{
    if (argc != 4) {
        fprintf(stderr, "usage: file-copy FROM BUFFERED-COPY MAPPED-COPY\n");
        return 1;
    }
    if (!copy_buffered(argv[1], argv[2]) || !copy_mapped(argv[1], argv[3])) {
        perror("file-copy");
        return 1;
    }
    const bool good = same(argv[1], argv[2]) && same(argv[1], argv[3]);
    printf(good ? "Both copies are the same as the original.\n" : "A copy differs from the original.\n");
    return good ? 0 : 1;
}
