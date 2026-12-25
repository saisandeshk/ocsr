#include "check.h"
#include "heap.h"
#include <limits.h>

struct buddy;
struct buddy *buddy_new(size_t pages);
long buddy_alloc(struct buddy *b, size_t pages);
bool buddy_free(struct buddy *b, long first);
size_t buddy_free_blocks(const struct buddy *b, unsigned order);
void buddy_delete(struct buddy *b);

static struct buddy *region(size_t pages) { struct buddy *b = buddy_new(pages); CHECK(b != NULL); return b; }
/* The free blocks of 1, 2, 4 and 8 pages, as in "0 1 1 0". */
static const char *blocks(const struct buddy *b)
{
    static char s[80]; snprintf(s, sizeof s, "%zu %zu %zu %zu", buddy_free_blocks(b, 0), buddy_free_blocks(b, 1), buddy_free_blocks(b, 2), buddy_free_blocks(b, 3)); return s;
}
/* A block that must be granted. */
static long block(struct buddy *b, size_t pages) { long first = buddy_alloc(b, pages); CHECK(first >= 0); return first; }
/* Takes all pages one by one. Every page has to come once. */
static void take_singles(struct buddy *b, long pages)
{
    bool *seen = calloc((size_t)pages, 1);
    for (long i = 0; i < pages; i++) { long first = block(b, 1); CHECK(first < pages); CHECK(!seen[first]); seen[first] = true; }
    free(seen);
}

TEST(a_new_region_is_one_free_block)
{
    struct buddy *b = region(8);
    CHECK_STR(blocks(b), "0 0 0 1");
    buddy_delete(b);
}
TEST(three_pages_take_four)
{
    struct buddy *b = region(8); long first = block(b, 3);
    CHECK_EQ(first % 4, 0);
    CHECK_STR(blocks(b), "0 0 1 0");
    block(b, 4);
    CHECK_STR(blocks(b), "0 0 0 0");
    buddy_delete(b);
}
TEST(a_large_block_is_halved_until_a_half_fits)
{
    struct buddy *b = region(8); block(b, 1);
    CHECK_STR(blocks(b), "1 1 1 0");
    buddy_delete(b);
}
TEST(a_request_takes_the_smallest_block_that_is_large_enough)
{
    struct buddy *b = region(8); block(b, 1);
    block(b, 2);
    CHECK_STR(blocks(b), "1 0 1 0");
    block(b, 1);
    CHECK_STR(blocks(b), "0 0 1 0");
    buddy_delete(b);
}
TEST(both_halves_freed_make_the_whole_available_again)
{
    for (int lower_first = 0; lower_first < 2; lower_first++) {
        struct buddy *b = region(8); long x = block(b, 4), y = block(b, 4), low = x < y ? x : y, high = x + y - low;
        CHECK_EQ(low, 0); CHECK_EQ(high, 4);
        CHECK(buddy_free(b, lower_first ? low : high));
        CHECK_STR(blocks(b), "0 0 1 0");
        CHECK(buddy_free(b, lower_first ? high : low));
        CHECK_STR(blocks(b), "0 0 0 1");
        CHECK_EQ(block(b, 8), 0);
        buddy_delete(b);
    }
}
TEST(neighbors_that_are_not_buddies_stay_apart)
{
    struct buddy *b = region(8); take_singles(b, 8);
    CHECK(buddy_free(b, 1));
    CHECK(buddy_free(b, 2)); /* 1 belongs to 0, 2 to 3 */
    CHECK_STR(blocks(b), "2 0 0 0");
    CHECK(buddy_free(b, 3));
    CHECK_STR(blocks(b), "1 1 0 0");
    CHECK(buddy_free(b, 4)); /* next to the block of 2 and 3 */
    CHECK_STR(blocks(b), "2 1 0 0");
    buddy_delete(b);
}
TEST(merging_goes_on_up_to_the_whole_region)
{
    struct buddy *b = region(8); long order[] = { 5, 0, 3, 6, 1, 7, 2, 4 }; const char *then[] = { "1 0 0 0", "2 0 0 0", "3 0 0 0", "4 0 0 0", "3 1 0 0", "2 2 0 0", "1 1 1 0", "0 0 0 1" };
    take_singles(b, 8);
    CHECK_STR(blocks(b), "0 0 0 0");
    for (int i = 0; i < 8; i++) { CHECK(buddy_free(b, order[i])); CHECK_STR(blocks(b), then[i]); }
    buddy_delete(b);
}
TEST(a_buddy_that_is_split_does_not_merge)
{
    struct buddy *b = region(4); long pair = block(b, 2), x = block(b, 1), y = block(b, 1);
    CHECK(buddy_free(b, x));
    CHECK(buddy_free(b, pair)); /* one half of its buddy is free, the other is not */
    CHECK_STR(blocks(b), "1 1 0 0");
    CHECK_EQ(buddy_alloc(b, 4), -1);
    CHECK(buddy_free(b, y));
    CHECK_STR(blocks(b), "0 0 1 0");
    buddy_delete(b);
}
TEST(enough_free_pages_are_not_always_a_block)
{
    struct buddy *b = region(8); take_singles(b, 8);
    for (long page = 0; page < 8; page += 2) CHECK(buddy_free(b, page));
    CHECK_STR(blocks(b), "4 0 0 0");
    CHECK_EQ(buddy_alloc(b, 2), -1);
    CHECK_STR(blocks(b), "4 0 0 0");
    CHECK_EQ(block(b, 1) % 2, 0);
    buddy_delete(b);
}
TEST(only_the_first_page_of_a_granted_block_can_be_freed)
{
    struct buddy *b = region(16); long four = block(b, 4), wild[] = { -1, 16, 17, 1000000000, LONG_MAX, LONG_MIN };
    for (long inside = 1; inside < 4; inside++) CHECK(!buddy_free(b, four + inside));
    for (size_t i = 0; i < sizeof wild / sizeof *wild; i++) CHECK(!buddy_free(b, wild[i]));
    CHECK(!buddy_free(b, four ^ 4)); /* free already */
    CHECK_STR(blocks(b), "0 0 1 1");
    CHECK(buddy_free(b, four));
    CHECK(!buddy_free(b, four));
    CHECK_EQ(buddy_free_blocks(b, 4), 1);
    CHECK_STR(blocks(b), "0 0 0 0");
    buddy_delete(b);
}
TEST(nothing_and_too_much_are_refused)
{
    struct buddy *b = region(8); size_t sizes[] = { 0, 9, 16, 1000000, SIZE_MAX / 2 + 2, SIZE_MAX };
    for (size_t i = 0; i < sizeof sizes / sizeof *sizes; i++) CHECK_EQ(buddy_alloc(b, sizes[i]), -1);
    CHECK_STR(blocks(b), "0 0 0 1");
    CHECK_EQ(buddy_free_blocks(b, 4), 0);
    buddy_delete(b);
}
TEST(a_region_can_be_a_single_page)
{
    struct buddy *b = region(1);
    CHECK_EQ(buddy_alloc(b, 2), -1);
    CHECK_EQ(block(b, 1), 0);
    CHECK_EQ(buddy_alloc(b, 1), -1);
    CHECK(buddy_free(b, 0));
    CHECK_STR(blocks(b), "1 0 0 0");
    buddy_delete(b);
}
/* Two thousand requests, the same every time. Beside them stands who owns each page. */
TEST(no_page_ever_belongs_to_two_blocks)
{
    enum { PAGES = 64 }; int owner[PAGES] = { 0 }; struct { long first; size_t size; } held[PAGES]; int n = 0; unsigned dice = 11; struct buddy *b = region(PAGES);
    for (int step = 1; step <= 2000; step++) {
        dice = dice * 1103515245u + 12345u; unsigned r = dice >> 16;
        if (r % 5 < 3) {
            size_t want = 1 + r / 5 % 9, size = 1; while (size < want) size *= 2;
            long first = buddy_alloc(b, want); if (first == -1) continue;
            CHECK(first >= 0); CHECK(first + (long)size <= PAGES); CHECK_EQ(first % (long)size, 0);
            for (size_t i = 0; i < size; i++) { CHECK_EQ(owner[first + (long)i], 0); owner[first + (long)i] = step; }
            held[n].first = first; held[n++].size = size;
        } else if (n) { int i = (int)(r / 5) % n; CHECK(buddy_free(b, held[i].first)); for (size_t k = 0; k < held[i].size; k++) owner[held[i].first + (long)k] = 0; held[i] = held[--n]; }
        size_t open = 0, counted = 0; for (int i = 0; i < PAGES; i++) open += !owner[i];
        for (unsigned order = 0; order <= 6; order++) counted += buddy_free_blocks(b, order) << order;
        CHECK_EQ(counted, open);
    }
    while (n) CHECK(buddy_free(b, held[--n].first));
    CHECK_EQ(buddy_free_blocks(b, 6), 1);
    buddy_delete(b);
}
TEST_WITHIN(sixty_thousand_pages_go_out_and_come_back_quickly, 2)
{
    long pages = 65536; struct buddy *b = region((size_t)pages); take_singles(b, pages);
    for (long page = 0; page < pages; page += 2) CHECK(buddy_free(b, page));
    CHECK_EQ(buddy_free_blocks(b, 0), 32768);
    for (long page = pages - 1; page > 0; page -= 2) CHECK(buddy_free(b, page));
    CHECK_EQ(buddy_free_blocks(b, 16), 1);
    buddy_delete(b);
}
TEST(delete_releases_everything)
{
    long before = heap.held; struct buddy *b = region(32); block(b, 1); block(b, 3);
    buddy_delete(b);
    CHECK_EQ(heap.held, before);
    for (int granted = 0; granted < 4; granted++) {
        heap.grants = granted; /* so many requests succeed, the next one fails */
        b = buddy_new(32); heap.grants = -1;
        if (granted == 0) CHECK(b == NULL);
        if (b) buddy_delete(b);
        CHECK_EQ(heap.held, before);
    }
}
