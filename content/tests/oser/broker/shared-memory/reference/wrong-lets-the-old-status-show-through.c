#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

/* What the two programs share: the same bytes at different addresses, so no pointer may be in it. */
struct record {
    uint32_t revision;
    char status[32]; /* filled up with zeros */
};

static int failed(const char *name)
{
    perror(name);
    return 1;
}

/* Stores a record in the object with this name. Returns the exit status. */
static int write_record(const char *name, uint32_t revision, const char *status)
{
    struct record r = { .revision = revision };
    size_t length = strlen(status);
    if (length == 0 || length >= sizeof r.status) {
        fprintf(stderr, "a status has 1 to %zu bytes\n", sizeof r.status - 1);
        return 1;
    }

    int fd = shm_open(name, O_CREAT | O_RDWR, 0600);
    if (fd < 0)
        return failed(name);
    /* A new object is empty. Memory behind its end cannot be used, even when it is mapped. */
    if (ftruncate(fd, sizeof r) < 0)
        return failed(name);
    struct record *shared = mmap(NULL, sizeof *shared, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    close(fd);
    if (shared == MAP_FAILED)
        return failed(name);
    shared->revision = r.revision;
    memcpy(shared->status, status, length);
    munmap(shared, sizeof *shared);
    return 0;
}

/* Prints the record in the object with this name, and removes the name. Returns the exit status. */
static int read_record(const char *name)
{
    int fd = shm_open(name, O_RDONLY, 0);
    if (fd < 0)
        return failed(name);
    struct stat st;
    if (fstat(fd, &st) < 0)
        return failed(name);
    if (st.st_size < (off_t)sizeof(struct record)) {
        fprintf(stderr, "%s: too small for a record\n", name);
        close(fd);
        return 1;
    }
    const struct record *shared = mmap(NULL, sizeof *shared, PROT_READ, MAP_SHARED, fd, 0);
    close(fd);
    if (shared == MAP_FAILED)
        return failed(name);
    struct record r = *shared;
    munmap((void *)shared, sizeof *shared);

    printf("revision %u, status %.*s\n", r.revision, (int)sizeof r.status, r.status);
    return shm_unlink(name) < 0 ? failed(name) : 0;
}

int main(int argc, char **argv)
{
    if (argc == 5 && strcmp(argv[1], "write") == 0)
        return write_record(argv[2], strtoul(argv[3], NULL, 10), argv[4]);
    if (argc == 3 && strcmp(argv[1], "read") == 0)
        return read_record(argv[2]);
    fprintf(stderr, "usage: shared-memory write name revision status | shared-memory read name\n");
    return 2;
}
