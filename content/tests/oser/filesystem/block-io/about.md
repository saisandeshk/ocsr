The tests call these functions. What is inside a `struct disk` is up to you: they only hold a pointer to one.

```c
enum { BLOCK = 512 };
struct disk;

/* A disk of this many blocks in memory. NULL when that is not possible. */
struct disk *disk_in_memory(long blocks);

/* The same in a file, which is made when it is not there. */
struct disk *disk_in_file(const char *path, long blocks);

/* One block by its number, from 0.
   False, and nothing changes, when there is no such block or it fails. */
bool disk_read(struct disk *d, long block, void *to);
bool disk_write(struct disk *d, long block, const void *from);

/* Marks an unused block as used and returns its number, or -1. */
long disk_take(struct disk *d);

/* Marks it as unused again. False when it was not used, holds the bitmap,
   or there is no such block. */
bool disk_release(struct disk *d, long block);

void disk_close(struct disk *d);
```

- A new disk is all zeros, apart from the bitmap. A file that is there already is opened as it is, and refused when its size is not that of `blocks` blocks.
- The bitmap lies in the first blocks of the disk, in as many as it needs. For up to 4096 blocks that is block 0 alone.
- Which blocks are used is known again when a file has been closed and opened. So are their bytes.
- A read or a write of a file may move fewer bytes than were asked for. In one test they always do.
- The tests write only to blocks that do not hold the bitmap.
