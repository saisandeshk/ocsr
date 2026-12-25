#include <fcntl.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

enum { BLOCK = 512 };

struct disk {
    int todo;
};

/* A disk of this many blocks in memory. NULL when that is not possible. */
struct disk *disk_in_memory(long blocks)
{
    (void)blocks;
    return NULL;
}

/* The same in a file, which is made when it is not there. */
struct disk *disk_in_file(const char *path, long blocks)
{
    (void)path, (void)blocks;
    return NULL;
}

/* One block by its number, from 0.
   False, and nothing changes, when there is no such block or it fails. */
bool disk_read(struct disk *d, long block, void *to)
{
    (void)d, (void)block, (void)to;
    return false;
}

bool disk_write(struct disk *d, long block, const void *from)
{
    (void)d, (void)block, (void)from;
    return false;
}

/* Marks an unused block as used and returns its number, or -1. */
long disk_take(struct disk *d)
{
    (void)d;
    return -1;
}

/* Marks it as unused again.
   False when it was not used, holds the bitmap, or there is no such block. */
bool disk_release(struct disk *d, long block)
{
    (void)d, (void)block;
    return false;
}

void disk_close(struct disk *d)
{
    (void)d;
}

int main(void)
{
    /* The same writes to a disk in memory and to one in a file: do both read the same? */
    return 0;
}
