#include <fcntl.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

enum { BLOCK = 512, BITS = BLOCK * 8 /* in one block of the bitmap */ };

struct disk {
    long blocks;
    /* How this kind moves a block. The number has been checked already. */
    bool (*read)(struct disk *d, long block, void *to);
    bool (*write)(struct disk *d, long block, const void *from);
    unsigned char *memory;
    int file;
};

/* ── In memory ── */

static bool memory_read(struct disk *d, long block, void *to)
{
    memcpy(to, d->memory + block * BLOCK, BLOCK);
    return true;
}

static bool memory_write(struct disk *d, long block, const void *from)
{
    memcpy(d->memory + block * BLOCK, from, BLOCK);
    return true;
}

/* ── In a file ── */

static bool file_read(struct disk *d, long block, void *to)
{
    for (size_t done = 0; done < BLOCK;) {
        ssize_t n = pread(d->file, (char *)to + done, BLOCK - done, block * BLOCK + (off_t)done);
        if (n <= 0)
            return false;
        done += (size_t)n;
    }
    return true;
}

static bool file_write(struct disk *d, long block, const void *from)
{
    for (size_t done = 0; done < BLOCK;) {
        ssize_t n = pwrite(d->file, (const char *)from + done, BLOCK - done, block * BLOCK + (off_t)done);
        if (n <= 0)
            return false;
        done += (size_t)n;
    }
    return true;
}

/* ── For both ── */

static bool exists(const struct disk *d, long block)
{
    return block >= 0 && block < d->blocks;
}

bool disk_read(struct disk *d, long block, void *to)
{
    return exists(d, block) && d->read(d, block, to);
}

bool disk_write(struct disk *d, long block, const void *from)
{
    return exists(d, block) && d->write(d, block, from);
}

static long bitmap_blocks(const struct disk *d)
{
    return d->blocks / BITS + (d->blocks % BITS != 0);
}

/* Sets the bit of a block, or clears it. False when it was like that before. */
static bool mark(struct disk *d, long block, bool used)
{
    unsigned char map[BLOCK], bit = (unsigned char)(1u << block % 8);
    unsigned char *byte = &map[block % BITS / 8];
    if (!disk_read(d, block / BITS, map) || !!(*byte & bit) == used)
        return false;
    *byte ^= bit;
    return disk_write(d, block / BITS, map);
}

long disk_take(struct disk *d)
{
    unsigned char map[BLOCK];
    for (long block = 0; block < d->blocks; block++) {
        if (block % BITS == 0 && !disk_read(d, block / BITS, map))
            return -1;
        if (!(map[block % BITS / 8] >> block % 8 & 1))
            return mark(d, block, true) ? block : -1;
    }
    return -1;
}

bool disk_release(struct disk *d, long block)
{
    return exists(d, block) && block >= bitmap_blocks(d) && mark(d, block, false);
}

void disk_close(struct disk *d)
{
    if (!d)
        return;
    if (d->file >= 0)
        close(d->file);
    free(d->memory);
    free(d);
}

/* The bitmap's own blocks are never for anybody else. */
static struct disk *formatted(struct disk *d)
{
    for (long block = 0; block < bitmap_blocks(d); block++)
        if (!mark(d, block, true)) {
            disk_close(d);
            return NULL;
        }
    return d;
}

struct disk *disk_in_memory(long blocks)
{
    struct disk *d = calloc(1, sizeof *d);
    if (!d)
        return NULL;
    *d = (struct disk){blocks, memory_read, memory_write, calloc((size_t)blocks, BLOCK), -1};
    if (!d->memory) {
        free(d);
        return NULL;
    }
    return formatted(d);
}

struct disk *disk_in_file(const char *path, long blocks)
{
    struct disk *d = calloc(1, sizeof *d);
    if (!d)
        return NULL;
    *d = (struct disk){blocks, file_read, file_write, NULL, open(path, O_RDWR | O_CREAT | O_EXCL, 0644)};
    if (d->file >= 0) {
        if (ftruncate(d->file, blocks * BLOCK) == 0)
            return formatted(d);
    } else {
        struct stat s;
        d->file = open(path, O_RDWR);
        if (d->file >= 0 && fstat(d->file, &s) == 0 && s.st_size == blocks * BLOCK && ftruncate(d->file, 0) == 0 && ftruncate(d->file, blocks * BLOCK) == 0)
            return formatted(d);
    }
    disk_close(d);
    return NULL;
}

int main(void)
{
    struct disk *disks[] = {disk_in_memory(8), disk_in_file("disk.img", 8)};
    char block[BLOCK] = "hello", back[BLOCK];
    for (int i = 0; i < 2; i++) {
        if (!disks[i])
            continue;
        long at = disk_take(disks[i]);
        disk_write(disks[i], at, block);
        disk_read(disks[i], at, back);
        printf("block %ld of the disk in %s says %s\n", at, i ? "a file" : "memory", back);
        disk_close(disks[i]);
    }
    unlink("disk.img");
    return 0;
}
