#include "check.h"
#include "heap.h"

struct range { uint64_t start, end; };
struct regions;
struct regions *regions_new(void);
bool regions_map(struct regions *r, uint64_t start, uint64_t end);
bool regions_unmap(struct regions *r, uint64_t start, uint64_t end);
bool regions_lookup(const struct regions *r, uint64_t address, struct range *found);
bool regions_lookup_recursive(const struct regions *r, uint64_t address, struct range *found, size_t *depth);
size_t regions_dump(const struct regions *r, struct range *to, size_t max);
void regions_free(struct regions *r);

static struct regions *none(void)
{
    struct regions *r = regions_new();
    CHECK(r != NULL);
    return r;
}
/* All ranges as text: "0x1000-0x2000 0x3000-0x4000". */
static const char *listed(const struct regions *r)
{
    static char text[1000];
    struct range all[20];
    size_t n = regions_dump(r, all, 20), used = 0;
    CHECK(n <= 20);
    text[0] = 0;
    for (size_t i = 0; i < n; i++)
        used += snprintf(text + used, sizeof text - used, "%s0x%jx-0x%jx", i ? " " : "", (uintmax_t)all[i].start, (uintmax_t)all[i].end);
    return text;
}
/* The range an address is in, as text, or "none". Both searches have to say the same. */
static const char *around(const struct regions *r, uint64_t address)
{
    static char text[100];
    struct range a = { 0 }, b = { 0 };
    size_t depth = 0;
    bool found = regions_lookup(r, address, &a), recursive = regions_lookup_recursive(r, address, &b, &depth);
    CHECK_EQ(recursive, found);
    CHECK(depth >= 1);
    if (!found) return "none";
    CHECK_EQ(b.start, a.start);
    CHECK_EQ(b.end, a.end);
    snprintf(text, sizeof text, "0x%jx-0x%jx", (uintmax_t)a.start, (uintmax_t)a.end);
    return text;
}

TEST(an_address_inside_a_range_is_found)
{
    struct regions *r = none();
    CHECK(regions_map(r, 0x1000, 0x4000));
    CHECK_STR(around(r, 0x2345), "0x1000-0x4000");
    regions_free(r);
}
TEST(the_start_belongs_to_a_range_and_the_end_does_not)
{
    struct regions *r = none();
    CHECK(regions_map(r, 0x1000, 0x4000));
    CHECK_STR(around(r, 0x0FFF), "none");
    CHECK_STR(around(r, 0x1000), "0x1000-0x4000");
    CHECK_STR(around(r, 0x3FFF), "0x1000-0x4000");
    CHECK_STR(around(r, 0x4000), "none");
    regions_free(r);
}
TEST(nothing_is_found_when_nothing_is_mapped)
{
    struct regions *r = none();
    CHECK_STR(around(r, 0), "none");
    CHECK_STR(around(r, UINT64_MAX), "none");
    CHECK_STR(listed(r), "");
    regions_free(r);
}
TEST(ranges_are_kept_in_order)
{
    struct regions *r = none();
    CHECK(regions_map(r, 0x5000, 0x6000));
    CHECK(regions_map(r, 0x1000, 0x2000));
    CHECK(regions_map(r, 0x9000, 0xB000));
    CHECK(regions_map(r, 0x3000, 0x4000));
    CHECK_STR(listed(r), "0x1000-0x2000 0x3000-0x4000 0x5000-0x6000 0x9000-0xb000");
    CHECK_STR(around(r, 0x3800), "0x3000-0x4000");
    CHECK_STR(around(r, 0x4800), "none"); /* a gap */
    CHECK_STR(around(r, 0xAFFF), "0x9000-0xb000");
    struct range two[2];
    CHECK_EQ(regions_dump(r, two, 2), 4);
    CHECK_EQ(two[1].start, 0x3000);
    regions_free(r);
}
TEST(an_overlap_is_refused)
{
    struct regions *r = none();
    CHECK(regions_map(r, 0x3000, 0x6000));
    CHECK(regions_map(r, 0x8000, 0x9000));
    static const uint64_t bad[][2] = {
        { 0x3000, 0x6000 }, { 0x4000, 0x5000 }, { 0x2000, 0x7000 }, { 0x2000, 0x4000 },
        { 0x5000, 0x7000 }, { 0x1000, 0xA000 }, { 0x7000, 0x9000 }, { 0x3000, 0x4000 },
    };
    for (int i = 0; i < 8; i++) CHECK(!regions_map(r, bad[i][0], bad[i][1]));
    CHECK_STR(listed(r), "0x3000-0x6000 0x8000-0x9000");
    regions_free(r);
}
TEST(ranges_that_touch_do_not_overlap)
{
    struct regions *r = none();
    CHECK(regions_map(r, 0x3000, 0x4000));
    CHECK(regions_map(r, 0x4000, 0x5000));
    CHECK(regions_map(r, 0x2000, 0x3000));
    CHECK_STR(listed(r), "0x2000-0x3000 0x3000-0x4000 0x4000-0x5000");
    CHECK_STR(around(r, 0x4000), "0x4000-0x5000");
    regions_free(r);
}
TEST(empty_ranges_and_parts_of_pages_are_refused)
{
    struct regions *r = none();
    CHECK(regions_map(r, 0x1000, 0x9000));
    static const uint64_t bad[][2] = { { 0xA000, 0xA000 }, { 0xC000, 0xB000 }, { 0xA001, 0xB000 }, { 0xA000, 0xA800 } };
    for (int i = 0; i < 4; i++) {
        CHECK(!regions_map(r, bad[i][0], bad[i][1]));
        CHECK(!regions_unmap(r, bad[i][0] - 0x8000, bad[i][1] - 0x8000));
    }
    CHECK_STR(listed(r), "0x1000-0x9000");
    regions_free(r);
}
TEST(unmapping_the_middle_leaves_two_ranges)
{
    struct regions *r = none();
    CHECK(regions_map(r, 0x1000, 0x4000));
    CHECK(regions_unmap(r, 0x2000, 0x3000));
    CHECK_STR(listed(r), "0x1000-0x2000 0x3000-0x4000");
    CHECK_STR(around(r, 0x2000), "none");
    CHECK_STR(around(r, 0x3000), "0x3000-0x4000");
    regions_free(r);
}
TEST(unmapping_the_start_or_the_end_leaves_one)
{
    struct regions *r = none();
    CHECK(regions_map(r, 0x1000, 0x6000));
    CHECK(regions_unmap(r, 0x1000, 0x2000));
    CHECK_STR(listed(r), "0x2000-0x6000");
    CHECK(regions_unmap(r, 0x5000, 0x8000));
    CHECK_STR(listed(r), "0x2000-0x5000");
    CHECK(regions_unmap(r, 0x2000, 0x5000));
    CHECK_STR(listed(r), "");
    regions_free(r);
}
TEST(unmapping_can_reach_over_several_ranges)
{
    struct regions *r = none();
    for (uint64_t a = 1; a < 10; a += 2) CHECK(regions_map(r, a << 12, (a + 1) << 12));
    CHECK(regions_map(r, 0xB000, 0xF000));
    CHECK(regions_unmap(r, 0x3000, 0xD000));
    CHECK_STR(listed(r), "0x1000-0x2000 0xd000-0xf000");
    CHECK(regions_unmap(r, 0x3000, 0xD000)); /* nothing is there any more, and that is no mistake */
    CHECK_STR(listed(r), "0x1000-0x2000 0xd000-0xf000");
    regions_free(r);
}
TEST(two_thousand_changes_leave_the_right_pages_mapped)
{
    /* A flag for each of 64 pages says what is right. */
    enum { PAGES = 64 };
    bool mapped[PAGES] = { 0 };
    struct regions *r = none();
    uint32_t random = 1;
    for (int i = 0; i < 2000; i++) {
        random = random * 1103515245 + 12345;
        uint64_t start = (random >> 16) % PAGES, end = start + 1 + (random >> 24) % 6;
        if (end > PAGES) end = PAGES;
        bool is_free = true;
        for (uint64_t p = start; p < end; p++) is_free &= !mapped[p];
        bool map = random >> 13 & 1;
        CHECK_EQ(map ? regions_map(r, start << 12, end << 12) : regions_unmap(r, start << 12, end << 12), !map || is_free);
        if (!map || is_free) for (uint64_t p = start; p < end; p++) mapped[p] = map;
        for (uint64_t p = 0; p < PAGES; p++) CHECK_EQ(strcmp(around(r, p << 12 | 0xFFF), "none") != 0, mapped[p]);
    }
    regions_free(r);
}
TEST(without_memory_nothing_changes)
{
    long held = heap.held;
    struct regions *r = none();
    uint64_t n = 0;
    heap.grants = 0;
    while (n < 10000 && regions_map(r, 2 * n << 12, (2 * n + 1) << 12)) n++; /* until the room is used up */
    heap.grants = -1;
    if (n == 0) CHECK(regions_map(r, 0, 0x1000));
    CHECK_EQ(regions_dump(r, NULL, 0), n ? n : 1);
    CHECK_STR(around(r, 0x10), "0x0-0x1000");
    regions_free(r);
    heap.grants = 0;
    r = regions_new();
    heap.grants = -1;
    CHECK(r == NULL);
    CHECK_EQ(heap.held, held);
}
TEST(a_range_that_cannot_be_split_stays_whole)
{
    /* Fills the room exactly, whatever its size, and then asks for a split. */
    struct regions *r = none();
    CHECK(regions_map(r, 0, 0x3000));
    uint64_t next = 0x10000;
    heap.grants = 0;
    while (next < 0x10000000 && regions_map(r, next, next + 0x1000)) next += 0x2000;
    size_t before = regions_dump(r, NULL, 0);
    bool split = regions_unmap(r, 0x1000, 0x2000); /* only who has set aside a lot of room can do it */
    heap.grants = -1;
    CHECK_EQ(regions_dump(r, NULL, 0), before + split);
    CHECK_STR(around(r, 0x1000), split ? "none" : "0x0-0x3000");
    CHECK(regions_unmap(r, 0x1000, 0x2000));
    CHECK_EQ(regions_dump(r, NULL, 0), before + 1);
    regions_free(r);
}
TEST(the_recursive_search_goes_only_as_deep_as_it_must)
{
    struct regions *r = none();
    for (uint64_t i = 0; i < 1024; i++) CHECK(regions_map(r, 2 * i << 12, (2 * i + 1) << 12));
    size_t deepest = 0;
    for (uint64_t page = 0; page < 2050; page++) {
        struct range found;
        size_t depth = 0;
        CHECK_EQ(regions_lookup_recursive(r, page << 12, &found, &depth), page < 2048 && page % 2 == 0);
        if (depth > deepest) deepest = depth;
    }
    CHECK(deepest <= 12);
    CHECK(deepest >= 10); /* fewer calls cannot tell 1,024 ranges apart */
    regions_free(r);
}
TEST_WITHIN(a_lookup_does_not_search_from_the_front, 3)
{
    struct regions *r = none();
    enum { N = 100000 };
    for (uint64_t i = 0; i < N; i++) CHECK(regions_map(r, 2 * i << 12, (2 * i + 1) << 12));
    struct range found;
    for (uint64_t i = 0; i < 1000000; i++) CHECK(regions_lookup(r, 2 * (i * 7919 % N) << 12, &found));
    regions_free(r);
}
