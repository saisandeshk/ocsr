#include "check.h"
#include "heap.h"

struct freelist;
struct freelist *freelist_new(size_t bytes);
void *freelist_alloc(struct freelist *f, size_t size);
void freelist_release(struct freelist *f, void *block);
size_t freelist_holes(const struct freelist *f, size_t *sizes, size_t max);
void freelist_free(struct freelist *f);

static struct freelist *region(size_t bytes)
{
    struct freelist *f = freelist_new(bytes);
    CHECK(f != NULL);
    return f;
}
/* A block full of one letter, and whether it still is. */
static char *take(struct freelist *f, size_t size, char letter)
{
    char *p = freelist_alloc(f, size);
    CHECK(p != NULL);
    CHECK_EQ((uintptr_t)p % 16, 0);
    return memset(p, letter, size);
}
static bool holds(const char *block, size_t size, char letter)
{
    for (size_t i = 0; i < size; i++)
        if (block[i] != letter) return false;
    return true;
}
static bool is_inside(const char *p, const char *block, size_t size) { return p >= block && p < block + size; }
/* The size of the only hole. */
static size_t only_hole(const struct freelist *f)
{
    size_t size = 0;
    CHECK_EQ(freelist_holes(f, &size, 1), 1);
    return size;
}

TEST(what_is_handed_out_can_be_used)
{
    struct freelist *f = region(4096);
    char *a = take(f, 100, 'a'), *b = take(f, 50, 'b'), *c = take(f, 1, 'c');
    CHECK(holds(a, 100, 'a'));
    CHECK(holds(b, 50, 'b'));
    CHECK(holds(c, 1, 'c'));
    freelist_free(f);
}
TEST(a_new_region_is_one_hole)
{
    struct freelist *f = region(4096);
    size_t size = only_hole(f);
    CHECK(size <= 4096);
    CHECK(size >= 4096 - 128);
    freelist_free(f);
}
TEST(the_rest_of_a_hole_stays_a_hole)
{
    struct freelist *f = region(4096);
    size_t before = only_hole(f);
    take(f, 100, 'a');
    size_t after = only_hole(f);
    CHECK(after <= before - 100);
    CHECK(after >= before - 100 - 128);
    freelist_free(f);
}
TEST(a_released_block_can_be_used_again)
{
    struct freelist *f = region(4096);
    char *p[20];
    int fit = 0;
    while (fit < 20 && (p[fit] = freelist_alloc(f, 400))) fit++;
    CHECK(fit >= 7);
    CHECK(fit <= 10);
    for (int round = 0; round < 50; round++) {
        for (int i = 0; i < fit; i++) freelist_release(f, p[i]);
        for (int i = 0; i < fit; i++) p[i] = take(f, 400, 'a' + i);
        for (int i = 0; i < fit; i++) CHECK(holds(p[i], 400, 'a' + i));
        CHECK(freelist_alloc(f, 400) == NULL);
    }
    freelist_free(f);
}
TEST(the_first_hole_is_taken_even_if_another_fits_better)
{
    struct freelist *f = region(4096);
    char *wide = take(f, 400, 'w');
    take(f, 16, '-');
    char *tight = take(f, 100, 't');
    take(f, 16, '-');
    freelist_release(f, tight);
    freelist_release(f, wide);
    CHECK(is_inside(take(f, 100, 'x'), wide, 400));
    freelist_free(f);
}
TEST(a_hole_that_is_too_small_is_passed_over)
{
    struct freelist *f = region(4096);
    char *small = take(f, 100, 's');
    take(f, 16, '-');
    char *large = take(f, 400, 'l');
    take(f, 16, '-');
    freelist_release(f, small);
    freelist_release(f, large);
    CHECK(is_inside(take(f, 350, 'x'), large, 400));
    CHECK(is_inside(take(f, 100, 'y'), small, 100)); /* it is still there for a request that fits */
    freelist_free(f);
}
TEST(a_block_becomes_one_hole_with_the_hole_after_it)
{
    struct freelist *f = region(4096);
    char *a = take(f, 200, 'a'), *b = take(f, 200, 'b');
    take(f, 16, '-');
    freelist_release(f, b);
    freelist_release(f, a);
    CHECK(is_inside(take(f, 400, 'x'), a, 200));
    freelist_free(f);
}
TEST(a_block_becomes_one_hole_with_the_hole_before_it)
{
    struct freelist *f = region(4096);
    char *a = take(f, 200, 'a'), *b = take(f, 200, 'b');
    take(f, 16, '-');
    freelist_release(f, a);
    freelist_release(f, b);
    CHECK(is_inside(take(f, 400, 'x'), a, 200));
    freelist_free(f);
}
TEST(a_block_between_two_holes_makes_them_one)
{
    struct freelist *f = region(4096);
    char *a = take(f, 200, 'a'), *b = take(f, 200, 'b'), *c = take(f, 200, 'c');
    take(f, 16, '-');
    freelist_release(f, a);
    freelist_release(f, c);
    CHECK_EQ(freelist_holes(f, NULL, 0), 3); /* a, c, and the rest of the region */
    freelist_release(f, b);
    CHECK_EQ(freelist_holes(f, NULL, 0), 2);
    CHECK(is_inside(take(f, 600, 'x'), a, 200));
    freelist_free(f);
}
TEST(holes_with_a_block_between_them_stay_apart)
{
    struct freelist *f = region(4096);
    char *a = take(f, 200, 'a'), *b = take(f, 200, 'b'), *c = take(f, 200, 'c');
    take(f, 16, '-');
    take(f, only_hole(f), '-');
    freelist_release(f, a);
    freelist_release(f, c);
    CHECK_EQ(freelist_holes(f, NULL, 0), 2);
    CHECK(freelist_alloc(f, 400) == NULL); /* enough is free, but not in one piece */
    CHECK(holds(b, 200, 'b'));
    freelist_free(f);
}
TEST(in_whatever_order_blocks_are_released_one_hole_is_left)
{
    struct freelist *f = region(2048);
    size_t whole = only_hole(f);
    for (int order = 0; order < 4 * 4 * 4 * 4; order++) {
        int at[] = { order % 4, order / 4 % 4, order / 16 % 4, order / 64 };
        if ((1 << at[0] | 1 << at[1] | 1 << at[2] | 1 << at[3]) != 15) continue;
        char *p[4];
        for (int i = 0; i < 4; i++) p[i] = take(f, 100 + 50 * i, 'a' + i);
        for (int i = 0; i < 4; i++) {
            CHECK(holds(p[at[i]], 100 + 50 * at[i], 'a' + at[i]));
            freelist_release(f, p[at[i]]);
        }
        CHECK_EQ(only_hole(f), whole);
    }
    freelist_free(f);
}
TEST(a_hole_can_be_taken_whole)
{
    struct freelist *f = region(1024);
    size_t whole = only_hole(f);
    CHECK(freelist_alloc(f, whole + 1) == NULL);
    char *p = take(f, whole, 'x');
    CHECK_EQ(freelist_holes(f, NULL, 0), 0);
    CHECK(freelist_alloc(f, 1) == NULL);
    freelist_release(f, p);
    CHECK_EQ(only_hole(f), whole);
    freelist_free(f);
}
TEST(no_byte_is_lost_whatever_the_size)
{
    struct freelist *f = region(1024);
    char *left = take(f, 100, 'l'), *middle = take(f, 200, 'm'), *right = take(f, 100, 'r');
    freelist_release(f, middle);
    size_t before[2] = { 0 }, after[2] = { 0 };
    CHECK_EQ(freelist_holes(f, before, 2), 2);
    CHECK(before[0] >= 200);
    for (size_t size = 1; size <= before[0]; size++) {
        char *p = take(f, size, 'x');
        CHECK(is_inside(p, middle, 200));
        CHECK(holds(left, 100, 'l') && holds(right, 100, 'r'));
        freelist_release(f, p);
        CHECK_EQ(freelist_holes(f, after, 2), 2);
        CHECK_EQ(after[0], before[0]);
        CHECK_EQ(after[1], before[1]);
    }
    freelist_free(f);
}
TEST(a_request_that_does_not_fit_changes_nothing)
{
    struct freelist *f = region(1024);
    char *a = take(f, 100, 'a');
    size_t hole = only_hole(f);
    CHECK(freelist_alloc(f, 1024) == NULL);
    for (size_t less = 0; less < 100; less++) CHECK(freelist_alloc(f, SIZE_MAX - less) == NULL);
    CHECK_EQ(only_hole(f), hole);
    CHECK(holds(a, 100, 'a'));
    freelist_free(f);
}
TEST(ten_thousand_requests_and_releases_leave_everything_in_order)
{
    enum { BLOCKS = 40 };
    struct { char *at; size_t size; } b[BLOCKS] = { { 0 } };
    struct freelist *f = region(8192);
    size_t whole = only_hole(f);
    uint32_t random = 1;
    for (int i = 0; i < 10000; i++) {
        random = random * 1103515245 + 12345;
        int k = (random >> 16) % BLOCKS;
        if (b[k].at) {
            CHECK(holds(b[k].at, b[k].size, 'A' + k));
            freelist_release(f, b[k].at);
            b[k].at = NULL;
        } else {
            b[k].size = 1 + (random >> 8) % 400;
            b[k].at = freelist_alloc(f, b[k].size); /* NULL when the region is full */
            if (b[k].at) memset(b[k].at, 'A' + k, b[k].size);
        }
    }
    for (int k = 0; k < BLOCKS; k++)
        if (b[k].at) freelist_release(f, b[k].at);
    CHECK_EQ(only_hole(f), whole);
    freelist_free(f);
}
TEST(only_a_new_region_asks_for_memory_and_all_of_it_is_released)
{
    long held = heap.held;
    struct freelist *f = region(1024);
    long taken = heap.taken;
    char *a = take(f, 100, 'a');
    take(f, 100, 'b');
    freelist_release(f, a);
    CHECK_EQ(heap.taken, taken);
    freelist_free(f);
    CHECK_EQ(heap.held, held);
}
TEST(without_memory_there_is_no_region)
{
    long held = heap.held;
    struct freelist *f = NULL;
    for (int grants = 0; f == NULL && grants < 10; grants++) {
        CHECK_EQ(heap.held, held);
        heap.grants = grants;
        f = freelist_new(1024);
        heap.grants = -1;
        if (grants == 0) CHECK(f == NULL);
    }
    CHECK(f != NULL);
    freelist_free(f);
    CHECK_EQ(heap.held, held);
}
