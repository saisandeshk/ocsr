#include "check.h"
#include "heap.h"

enum { NAMES = 32, FILES = 16, BLOCKS = 64, FILE_BLOCKS = 8, NAME_LENGTH = 27 };
struct fs;
struct fs *fs_new(void);
int fs_create(struct fs *fs, const char *name, int blocks);
int fs_find(const struct fs *fs, const char *name);
bool fs_link(struct fs *fs, const char *from, const char *to);
bool fs_remove(struct fs *fs, const char *name);
int fs_links(const struct fs *fs, int inode);
int fs_block(const struct fs *fs, int inode, int n);
int fs_used(const struct fs *fs);
void fs_delete(struct fs *fs);

/* The same calls with a name in memory that is written over right after. */
static int create(struct fs *fs, const char *name, int blocks) { char s[40]; strcpy(s, name); int inode = fs_create(fs, s, blocks); memset(s, '#', sizeof s - 1); return inode; }
static bool link_(struct fs *fs, const char *from, const char *to) { char a[40], b[40]; strcpy(a, from); strcpy(b, to); bool ok = fs_link(fs, a, b); memset(a, '#', 39); memset(b, '#', 39); return ok; }
static struct fs *fresh(void) { struct fs *fs = fs_new(); CHECK(fs != NULL); CHECK_EQ(fs_used(fs), 0); return fs; }
/* A file that must be possible. Its blocks have to be there. */
static int file(struct fs *fs, const char *name, int blocks)
{
    int inode = create(fs, name, blocks);
    CHECK(inode >= 0);
    for (int n = 0; n < blocks; n++) { int b = fs_block(fs, inode, n); CHECK(b >= 0); CHECK(b < BLOCKS); }
    CHECK_EQ(fs_block(fs, inode, blocks), -1); CHECK_EQ(fs_block(fs, inode, -1), -1);
    return inode;
}
static const char *numbered(int i) { static char s[4][16]; static int at; at = (at + 1) % 4; snprintf(s[at], sizeof s[at], "file-%d", i); return s[at]; }

TEST(a_file_is_found_by_its_name)
{
    struct fs *fs = fresh(); int inode = file(fs, "a", 3);
    CHECK_EQ(fs_find(fs, "a"), inode);
    CHECK_EQ(fs_find(fs, "b"), -1);
    CHECK_EQ(fs_links(fs, inode), 1);
    CHECK_EQ(fs_used(fs), 3);
    fs_delete(fs);
}
TEST(the_blocks_stay_until_the_last_name_is_removed)
{
    struct fs *fs = fresh(); int inode = file(fs, "a", 3), first = fs_block(fs, inode, 0);
    CHECK(link_(fs, "a", "b"));
    CHECK(fs_remove(fs, "a"));
    CHECK_EQ(fs_used(fs), 3);
    CHECK_EQ(fs_find(fs, "a"), -1);
    CHECK_EQ(fs_find(fs, "b"), inode);
    CHECK_EQ(fs_block(fs, inode, 0), first);
    CHECK(fs_remove(fs, "b"));
    CHECK_EQ(fs_used(fs), 0);
    CHECK_EQ(fs_find(fs, "b"), -1);
    fs_delete(fs);
}
TEST(two_names_lead_to_one_file)
{
    struct fs *fs = fresh(); int inode = file(fs, "a", 2);
    CHECK(link_(fs, "a", "b"));
    CHECK(link_(fs, "b", "c"));
    CHECK_EQ(fs_find(fs, "b"), inode);
    CHECK_EQ(fs_find(fs, "c"), inode);
    CHECK_EQ(fs_links(fs, inode), 3);
    CHECK_EQ(fs_used(fs), 2); /* a second name costs no block */
    CHECK(fs_remove(fs, "b"));
    CHECK_EQ(fs_links(fs, inode), 2);
    fs_delete(fs);
}
TEST(no_block_belongs_to_two_files)
{
    struct fs *fs = fresh(); bool taken[BLOCKS] = { 0 };
    for (int i = 0; i < 8; i++) { int inode = file(fs, numbered(i), FILE_BLOCKS); for (int n = 0; n < FILE_BLOCKS; n++) { int b = fs_block(fs, inode, n); CHECK(!taken[b]); taken[b] = true; } }
    CHECK_EQ(fs_used(fs), BLOCKS);
    CHECK_EQ(create(fs, "more", 1), -1);
    CHECK(fs_remove(fs, numbered(3)));
    file(fs, "more", FILE_BLOCKS);
    CHECK_EQ(fs_used(fs), BLOCKS);
    fs_delete(fs);
}
TEST(a_name_is_there_only_once)
{
    struct fs *fs = fresh(); int a = file(fs, "a", 1), b = file(fs, "b", 2);
    CHECK(a != b);
    CHECK_EQ(create(fs, "a", 3), -1);
    CHECK(!link_(fs, "a", "b")); CHECK(!link_(fs, "a", "a"));
    CHECK_EQ(fs_find(fs, "a"), a); CHECK_EQ(fs_find(fs, "b"), b);
    CHECK_EQ(fs_links(fs, a), 1); CHECK_EQ(fs_links(fs, b), 1); CHECK_EQ(fs_used(fs), 3);
    fs_delete(fs);
}
TEST(what_is_not_there_cannot_be_linked_or_removed)
{
    struct fs *fs = fresh(); file(fs, "a", 1);
    CHECK(!link_(fs, "x", "y")); CHECK_EQ(fs_find(fs, "y"), -1);
    CHECK(!fs_remove(fs, "x")); CHECK(!fs_remove(fs, ""));
    CHECK(fs_remove(fs, "a"));
    CHECK(!fs_remove(fs, "a"));
    CHECK_EQ(fs_used(fs), 0);
    fs_delete(fs);
}
TEST(names_that_begin_the_same_are_different)
{
    struct fs *fs = fresh(); char longest[NAME_LENGTH + 2]; memset(longest, 'n', NAME_LENGTH + 1); longest[NAME_LENGTH + 1] = 0;
    int a = file(fs, "note", 1), b = file(fs, "notes", 1);
    CHECK(a != b); CHECK_EQ(fs_find(fs, "note"), a); CHECK_EQ(fs_find(fs, "notes"), b); CHECK_EQ(fs_find(fs, "not"), -1);
    CHECK_EQ(create(fs, longest, 0), -1); /* 28 letters */
    CHECK(!link_(fs, "note", longest));
    CHECK_EQ(create(fs, "", 0), -1);
    longest[NAME_LENGTH] = 0;
    int c = file(fs, longest, 0);
    CHECK_EQ(fs_find(fs, longest), c);
    longest[NAME_LENGTH - 1] = 'x';
    CHECK_EQ(fs_find(fs, longest), -1);
    fs_delete(fs);
}
TEST(a_file_can_be_empty_and_has_at_most_eight_blocks)
{
    struct fs *fs = fresh(); int inode = file(fs, "empty", 0);
    CHECK_EQ(fs_used(fs), 0); CHECK_EQ(fs_find(fs, "empty"), inode); CHECK_EQ(fs_links(fs, inode), 1);
    CHECK_EQ(create(fs, "nine", 9), -1); CHECK_EQ(create(fs, "less", -1), -1);
    CHECK_EQ(fs_find(fs, "nine"), -1); CHECK_EQ(fs_used(fs), 0);
    file(fs, "eight", 8);
    fs_delete(fs);
}
TEST(a_file_that_does_not_fit_leaves_nothing_behind)
{
    struct fs *fs = fresh(); int inodes = 0;
    for (int i = 0; i < 7; i++) file(fs, numbered(i), 8);
    file(fs, "five", 5);
    for (int i = 0; i < 50; i++) { CHECK_EQ(create(fs, "four", 4), -1); CHECK_EQ(fs_find(fs, "four"), -1); CHECK_EQ(fs_used(fs), 61); }
    file(fs, "three", 3);
    CHECK_EQ(fs_used(fs), 64);
    while (create(fs, numbered(100 + inodes), 0) >= 0) inodes++;
    CHECK_EQ(inodes, FILES - 9);
    fs_delete(fs);
}
TEST(there_is_room_for_16_files_and_32_names)
{
    struct fs *fs = fresh();
    for (int i = 0; i < FILES; i++) file(fs, numbered(i), 1);
    CHECK_EQ(create(fs, "one more", 0), -1);
    for (int i = FILES; i < NAMES; i++) CHECK(link_(fs, numbered(i % FILES), numbered(i)));
    CHECK(!link_(fs, numbered(0), "one more"));
    CHECK_EQ(fs_links(fs, fs_find(fs, numbered(0))), 2);
    for (int i = 0; i < FILES; i++) CHECK(fs_remove(fs, numbered(i)));
    CHECK_EQ(fs_used(fs), FILES);
    CHECK_EQ(create(fs, "one more", 0), -1); /* names are free again, inodes are not */
    CHECK(fs_remove(fs, numbered(FILES)));
    file(fs, "one more", 1);
    fs_delete(fs);
}
TEST(a_number_without_a_file_has_no_names_and_no_blocks)
{
    struct fs *fs = fresh(); int wild[] = { -1, FILES, 1000000 }, inode = file(fs, "a", 2);
    for (int i = 0; i < 3; i++) { CHECK_EQ(fs_links(fs, wild[i]), 0); CHECK_EQ(fs_block(fs, wild[i], 0), -1); }
    CHECK(fs_remove(fs, "a"));
    CHECK_EQ(fs_links(fs, inode), 0); CHECK_EQ(fs_block(fs, inode, 0), -1);
    fs_delete(fs);
}
/* Three thousand steps, the same every time, beside a plain list of names. */
TEST(names_come_and_go_and_the_blocks_add_up)
{
    enum { MANY = 40 }; struct { int inode, blocks; } want[MANY]; int links[FILES] = { 0 }, names = 0, files = 0, used = 0; unsigned dice = 21; struct fs *fs = fresh();
    for (int i = 0; i < MANY; i++) want[i].inode = -1;
    for (int step = 0; step < 3000; step++) {
        dice = dice * 1103515245u + 12345u; unsigned r = dice >> 16; int a = (int)(r % MANY), b = (int)(r / MANY % MANY), blocks = (int)(r / 7 % 9);
        if (step % 3 == 0) {
            int inode = create(fs, numbered(a), blocks); bool ok = want[a].inode < 0 && names < NAMES && files < FILES && used + blocks <= BLOCKS;
            CHECK_EQ(inode >= 0, ok); if (ok) { CHECK_EQ(links[inode], 0); want[a].inode = inode; want[a].blocks = blocks; links[inode] = 1; names++; files++; used += blocks; }
        } else if (step % 3 == 1) {
            bool ok = want[a].inode >= 0 && want[b].inode < 0 && names < NAMES;
            CHECK_EQ(link_(fs, numbered(a), numbered(b)), ok); if (ok) { want[b] = want[a]; links[want[a].inode]++; names++; }
        } else {
            CHECK_EQ(fs_remove(fs, numbered(b)), want[b].inode >= 0);
            if (want[b].inode >= 0) { names--; if (--links[want[b].inode] == 0) { files--; used -= want[b].blocks; } want[b].inode = -1; }
        }
        CHECK_EQ(fs_used(fs), used); CHECK_EQ(fs_find(fs, numbered(a)), want[a].inode); CHECK_EQ(fs_find(fs, numbered(b)), want[b].inode);
        if (want[a].inode >= 0) CHECK_EQ(fs_links(fs, want[a].inode), links[want[a].inode]);
    }
    fs_delete(fs);
}
TEST(delete_releases_everything)
{
    long before = heap.held; struct fs *fs = fresh(); file(fs, "a", 3); link_(fs, "a", "b");
    fs_delete(fs);
    CHECK_EQ(heap.held, before);
    heap.grants = 0; fs = fs_new(); heap.grants = -1;
    CHECK(fs == NULL);
}
