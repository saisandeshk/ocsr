#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

/* What lies in the region. The status is in it, not a pointer to it: an address means nothing in another process. */
struct record {
    uint32_t mark; /* MARK, so that a region without a record is not taken for one */
    uint32_t revision;
    char status[32]; /* ends with a zero byte */
};

enum { MARK = 0x7265636f };

static int failed(const char *what)
{
    fprintf(stderr, "record: ");
    perror(what);
    return 1;
}

static int wrong(const char *name, const char *what)
{
    fprintf(stderr, "record: %s: %s\n", name, what);
    return 1;
}

static int write_record(const char *name, const char *number, const char *status)
{
    char *end;
    const long revision = strtol(number, &end, 10);
    if (end == number || *end || revision < 1 || revision > 1000000000)
        return wrong(number, "a revision is a number from 1 to 1000000000");
    struct record fresh = { .mark = MARK, .revision = (uint32_t)revision };
    const size_t length = strlen(status);
    if (length < 1 || length >= sizeof fresh.status)
        return wrong(status, "a status has 1 to 31 bytes");
    memcpy(fresh.status, status, length); /* the rest is zero already */

    const int fd = shm_open(name, O_RDWR | O_CREAT, 0600);
    if (fd < 0)
        return failed(name);
    if (ftruncate(fd, sizeof fresh) < 0)
        return failed(name);
    struct record *region = mmap(NULL, sizeof *region, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (region == MAP_FAILED)
        return failed(name);
    close(fd); /* the mapping stays */
    region->mark = MARK;
    region->revision = fresh.revision;
    memcpy(region->status, status, length);
    fprintf(stderr, "written at %p\n", (void *)region);
    return munmap(region, sizeof *region) < 0 ? failed(name) : 0;
}

static int read_record(const char *name)
{
    const int fd = shm_open(name, O_RDONLY, 0);
    struct stat about;
    if (fd < 0 || fstat(fd, &about) < 0)
        return failed(name);
    /* A look at a page behind the end of the object would end the program with SIGBUS. */
    if (about.st_size < (off_t)sizeof(struct record))
        return wrong(name, "too short for a record");
    const struct record *region = mmap(NULL, sizeof *region, PROT_READ, MAP_SHARED, fd, 0);
    if (region == MAP_FAILED)
        return failed(name);
    close(fd);
    if (region->mark != MARK || !memchr(region->status, '\0', sizeof region->status))
        return wrong(name, "no record in it");
    printf("revision %u, status %s\n", region->revision, region->status);
    fprintf(stderr, "read at %p\n", (void *)region);
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 5 && strcmp(argv[1], "write") == 0)
        return write_record(argv[2], argv[3], argv[4]);
    if (argc == 3 && strcmp(argv[1], "read") == 0)
        return read_record(argv[2]);
    if (argc == 3 && strcmp(argv[1], "remove") == 0)
        return shm_unlink(argv[2]) < 0 ? failed(argv[2]) : 0;
    fprintf(stderr, "usage: record write NAME REVISION STATUS | read NAME | remove NAME\n");
    return 1;
}
