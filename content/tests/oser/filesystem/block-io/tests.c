#include "check.h"
#include "heap.h"
#include <dirent.h>
#include <fcntl.h>
#include <limits.h>
#include <sys/stat.h>
#include <sys/syscall.h>

enum { BLOCK = 512 };
struct disk;
struct disk *disk_in_memory(long blocks);
struct disk *disk_in_file(const char *path, long blocks);
bool disk_read(struct disk *d, long block, void *to);
bool disk_write(struct disk *d, long block, const void *from);
long disk_take(struct disk *d);
bool disk_release(struct disk *d, long block);
void disk_close(struct disk *d);

/* Stand in for the calls that move bytes. When `most` is set, none of them moves more than that. */
static size_t most;
static size_t cut(size_t n) { return most && n > most ? most : n; }
ssize_t pread(int fd, void *to, size_t n, off_t at) { return syscall(SYS_pread64, fd, to, cut(n), at); }
ssize_t pwrite(int fd, const void *from, size_t n, off_t at) { return syscall(SYS_pwrite64, fd, from, cut(n), at); }
ssize_t pread64(int fd, void *to, size_t n, off_t at) { return pread(fd, to, n, at); }
ssize_t pwrite64(int fd, const void *from, size_t n, off_t at) { return pwrite(fd, from, n, at); }
ssize_t read(int fd, void *to, size_t n) { return syscall(SYS_read, fd, to, cut(n)); }
ssize_t write(int fd, const void *from, size_t n) { return syscall(SYS_write, fd, from, cut(n)); }

/* The tests run in a folder of their own, and each uses a name of its own. */
static struct disk *in_memory(long blocks) { struct disk *d = disk_in_memory(blocks); CHECK(d != NULL); return d; }
static struct disk *in_file(const char *name, long blocks) { struct disk *d = disk_in_file(name, blocks); CHECK(d != NULL); return d; }
static void put(struct disk *d, long block, int letter) { char bytes[BLOCK]; memset(bytes, letter, BLOCK); CHECK(disk_write(d, block, bytes)); }
/* Whether a block is full of this letter. */
static bool holds(struct disk *d, long block, int letter) { char bytes[BLOCK]; memset(bytes, '?', BLOCK); CHECK(disk_read(d, block, bytes)); for (int i = 0; i < BLOCK; i++) if (bytes[i] != letter) return false; return true; }
static int open_files(void) { int n = 0; DIR *d = opendir("/proc/self/fd"); while (readdir(d)) n++; closedir(d); return n; }

TEST(a_new_disk_is_all_zeros)
{
    struct disk *m = in_memory(8), *f = in_file("zeros", 8);
    for (long block = 1; block < 8; block++) { CHECK(holds(m, block, 0)); CHECK(holds(f, block, 0)); }
    disk_close(m); disk_close(f);
}
TEST(writing_a_block_leaves_its_neighbors_alone)
{
    struct disk *m = in_memory(8), *f = in_file("neighbors", 8);
    put(m, 3, 'x'); put(f, 3, 'x');
    CHECK(holds(m, 3, 'x')); CHECK(holds(m, 2, 0)); CHECK(holds(m, 4, 0));
    CHECK(holds(f, 3, 'x')); CHECK(holds(f, 2, 0)); CHECK(holds(f, 4, 0));
    disk_close(m); disk_close(f);
}
TEST(block_3_starts_at_byte_1536_of_the_file)
{
    struct disk *f = in_file("offsets", 8); put(f, 3, 'x'); put(f, 7, 'y'); disk_close(f);
    int fd = open("offsets", O_RDONLY); struct stat s; char all[8 * BLOCK]; CHECK(fd >= 0); CHECK(fstat(fd, &s) == 0);
    CHECK_EQ(s.st_size, 8 * BLOCK);
    CHECK_EQ(pread(fd, all, sizeof all, 0), sizeof all);
    for (int i = BLOCK; i < 8 * BLOCK; i++) CHECK_EQ(all[i], i / BLOCK == 3 ? 'x' : i / BLOCK == 7 ? 'y' : 0);
    close(fd);
}
TEST(there_is_a_last_block_and_none_after_it)
{
    struct disk *disks[] = { in_memory(8), in_file("last", 8) }; char bytes[BLOCK] = "untouched";
    long outside[] = { 8, 9, -1, 1L << 32, LONG_MAX, LONG_MIN, (1L << 55) + 3, -(1L << 55) + 3 }; /* the last two times 512 are 1536, when nobody looks */
    for (int i = 0; i < 2; i++) {
        put(disks[i], 7, 'z');
        CHECK(holds(disks[i], 7, 'z'));
        for (size_t k = 0; k < sizeof outside / sizeof *outside; k++) { CHECK(!disk_write(disks[i], outside[k], bytes)); CHECK(!disk_read(disks[i], outside[k], bytes)); }
        CHECK_STR(bytes, "untouched"); CHECK(holds(disks[i], 3, 0));
        disk_close(disks[i]);
    }
    struct stat s; CHECK(stat("last", &s) == 0); CHECK_EQ(s.st_size, 8 * BLOCK);
}
TEST(memory_and_file_give_the_same_answers)
{
    struct disk *m = in_memory(20), *f = in_file("same", 20); unsigned dice = 9; char a[BLOCK], b[BLOCK];
    for (int step = 0; step < 500; step++) {
        dice = dice * 1103515245u + 12345u; long block = 1 + (long)(dice >> 16) % 22; memset(a, 'a' + step % 26, BLOCK);
        CHECK_EQ(disk_write(m, block, a), block < 20); CHECK_EQ(disk_write(f, block, a), block < 20);
    }
    for (long block = 1; block < 20; block++) { CHECK(disk_read(m, block, a)); CHECK(disk_read(f, block, b)); CHECK_MEM(b, a, BLOCK); }
    disk_close(m); disk_close(f);
}
TEST(every_block_but_the_bitmaps_is_given_out_once)
{
    struct disk *disks[] = { in_memory(8), in_file("taken", 8) };
    for (int i = 0; i < 2; i++) {
        bool seen[8] = { 0 };
        for (int n = 0; n < 7; n++) { long block = disk_take(disks[i]); CHECK(block > 0); CHECK(block < 8); CHECK(!seen[block]); seen[block] = true; }
        CHECK_EQ(disk_take(disks[i]), -1);
        disk_close(disks[i]);
    }
}
TEST(using_a_block_does_not_harm_the_bitmap)
{
    struct disk *d = in_memory(8);
    for (int n = 0; n < 7; n++) put(d, disk_take(d), 0);
    CHECK_EQ(disk_take(d), -1);
    disk_close(d);
}
TEST(a_released_block_can_be_taken_again)
{
    struct disk *d = in_memory(8); long wild[] = { 0, 8, -1, LONG_MAX, LONG_MIN };
    CHECK(!disk_release(d, 5)); /* nobody took it yet */
    for (int n = 0; n < 7; n++) disk_take(d);
    CHECK(disk_release(d, 5));
    CHECK(!disk_release(d, 5));
    for (size_t i = 0; i < sizeof wild / sizeof *wild; i++) CHECK(!disk_release(d, wild[i]));
    CHECK_EQ(disk_take(d), 5);
    CHECK_EQ(disk_take(d), -1);
    disk_close(d);
}
TEST(a_file_remembers_its_blocks_and_which_are_used)
{
    struct disk *f = in_file("kept", 8); bool used[8] = { true };
    for (int n = 0; n < 4; n++) { long block = disk_take(f); used[block] = true; put(f, block, (int)('a' + block)); }
    disk_close(f); f = in_file("kept", 8);
    for (long block = 1; block < 8; block++) CHECK(holds(f, block, used[block] ? (int)('a' + block) : 0));
    for (int n = 0; n < 3; n++) { long block = disk_take(f); CHECK(block > 0); CHECK(!used[block]); used[block] = true; }
    CHECK_EQ(disk_take(f), -1);
    disk_close(f);
}
TEST(a_file_of_another_size_is_refused)
{
    disk_close(in_file("eight", 8));
    CHECK(disk_in_file("eight", 9) == NULL);
    CHECK(disk_in_file("eight", 7) == NULL);
    CHECK(disk_in_file("no/such/folder/disk", 8) == NULL);
    disk_close(in_file("eight", 8));
}
TEST(a_transfer_that_is_cut_short_is_finished)
{
    struct disk *f = in_file("short", 8);
    most = 100; put(f, 3, 'x'); bool there = holds(f, 3, 'x'); long block = disk_take(f); most = 0;
    CHECK(there);
    CHECK(holds(f, 3, 'x')); CHECK(holds(f, 4, 0));
    CHECK(block > 0); CHECK(disk_release(f, block));
    disk_close(f);
}
TEST(the_bitmap_of_a_large_disk_takes_several_blocks)
{
    struct disk *d = in_memory(10000); bool *seen = calloc(10000, 1);
    for (int n = 0; n < 9997; n++) { long block = disk_take(d); CHECK(block > 2); CHECK(block < 10000); CHECK(!seen[block]); seen[block] = true; }
    CHECK_EQ(disk_take(d), -1);
    CHECK(!disk_release(d, 2));
    CHECK(disk_release(d, 9999));
    CHECK_EQ(disk_take(d), 9999);
    free(seen); disk_close(d);
}
TEST(close_gives_everything_back)
{
    long before = heap.held; int files = open_files();
    disk_close(in_memory(8)); disk_close(in_file("closed", 8)); disk_close(in_file("closed", 8));
    CHECK(disk_in_file("closed", 9) == NULL);
    CHECK_EQ(heap.held, before);
    CHECK_EQ(open_files(), files);
}
