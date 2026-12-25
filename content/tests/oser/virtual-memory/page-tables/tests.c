#include "check.h"
#include "heap.h"

enum access { READ, WRITE };
enum outcome { TRANSLATED, NOT_MAPPED, PROTECTED };
struct page_table;
struct page_table *page_table_new(void);
bool page_table_map(struct page_table *t, uint32_t page, uint32_t frame, bool writable);
uint32_t page_table_entry(const struct page_table *t, uint32_t page);
enum outcome page_table_translate(const struct page_table *t, uint32_t address, enum access access, uint32_t *physical);
size_t page_table_leaves(const struct page_table *t);
void page_table_free(struct page_table *t);

enum { READ_ONLY = false, WRITABLE = true };
/* A number as it is written in the exercise: 0x5003. */
static const char *hex(uint32_t x)
{
    static char text[4][16];
    static int next;
    char *to = text[next++ % 4];
    snprintf(to, sizeof text[0], "0x%x", x);
    return to;
}
static const char *const outcomes[] = { "TRANSLATED", "NOT_MAPPED", "PROTECTED" };
static struct page_table *empty_table(void)
{
    struct page_table *t = page_table_new();
    CHECK(t != NULL);
    return t;
}
/* Where a read of this address ends up. */
static uint32_t physical_of(const struct page_table *t, uint32_t address)
{
    uint32_t physical = 0xDEADBEEF;
    CHECK_EQ(page_table_translate(t, address, READ, &physical), TRANSLATED);
    return physical;
}
static const char *try(const struct page_table *t, uint32_t address, enum access access)
{
    uint32_t physical;
    return outcomes[page_table_translate(t, address, access, &physical)];
}

TEST(the_page_becomes_a_frame_and_the_offset_stays)
{
    struct page_table *t = empty_table();
    CHECK(page_table_map(t, 1, 5, READ_ONLY));
    CHECK_STR(hex(physical_of(t, 0x1003)), "0x5003");
    CHECK_STR(hex(physical_of(t, 0x1000)), "0x5000");
    CHECK_STR(hex(physical_of(t, 0x1FFF)), "0x5fff");
    page_table_free(t);
}
TEST(an_entry_has_the_frame_and_two_flags)
{
    struct page_table *t = empty_table();
    CHECK(page_table_map(t, 1, 5, READ_ONLY));
    CHECK(page_table_map(t, 2, 0xABCDE, WRITABLE));
    CHECK_STR(hex(page_table_entry(t, 1)), "0x5001");
    CHECK_STR(hex(page_table_entry(t, 2)), "0xabcde003");
    page_table_free(t);
}
TEST(a_page_that_was_never_mapped_is_not_found)
{
    struct page_table *t = empty_table();
    CHECK_STR(try(t, 0x1003, READ), "NOT_MAPPED");
    CHECK(page_table_map(t, 1, 5, WRITABLE));
    CHECK_STR(try(t, 0x0FFF, READ), "NOT_MAPPED");
    CHECK_STR(try(t, 0x2000, READ), "NOT_MAPPED");
    CHECK_STR(try(t, 0x2000, WRITE), "NOT_MAPPED");
    CHECK_STR(try(t, 0x80000000, READ), "NOT_MAPPED"); /* it has no second table either */
    CHECK_EQ(page_table_entry(t, 2), 0);
    CHECK_EQ(page_table_entry(t, 0x80000), 0);
    page_table_free(t);
}
TEST(a_read_only_page_cannot_be_written)
{
    struct page_table *t = empty_table();
    CHECK(page_table_map(t, 1, 5, READ_ONLY));
    CHECK(page_table_map(t, 2, 6, WRITABLE));
    CHECK_STR(try(t, 0x1003, READ), "TRANSLATED");
    CHECK_STR(try(t, 0x1003, WRITE), "PROTECTED");
    uint32_t physical;
    CHECK_EQ(page_table_translate(t, 0x2003, WRITE, &physical), TRANSLATED);
    CHECK_STR(hex(physical), "0x6003");
    page_table_free(t);
}
TEST(neighboring_pages_can_have_frames_far_apart)
{
    struct page_table *t = empty_table();
    static const uint32_t pages[] = { 0, 1, 1022, 1023, 1024, 1025, 2047, 2048, 0xFFFFE, 0xFFFFF };
    for (uint32_t i = 0; i < 10; i++) CHECK(page_table_map(t, pages[i], 1000 * i + 7, WRITABLE));
    for (uint32_t i = 0; i < 10; i++) CHECK_STR(hex(physical_of(t, pages[i] << 12 | i)), hex((1000 * i + 7) << 12 | i));
    CHECK_STR(hex(physical_of(t, 0xFFFFFFFF)), hex(9007 << 12 | 0xFFF)); /* the last address of all */
    page_table_free(t);
}
TEST(frame_0_is_a_frame_like_any_other)
{
    struct page_table *t = empty_table();
    CHECK(page_table_map(t, 3, 0, READ_ONLY));
    CHECK_EQ(page_table_entry(t, 3), 1);
    CHECK_STR(hex(physical_of(t, 0x3123)), "0x123");
    CHECK_STR(try(t, 0x3123, WRITE), "PROTECTED");
    page_table_free(t);
}
TEST(a_second_table_is_made_when_its_first_page_is_mapped)
{
    struct page_table *near = empty_table(), *far = empty_table();
    CHECK_EQ(page_table_leaves(near), 0);
    CHECK_STR(try(near, 0x1000, READ), "NOT_MAPPED");
    CHECK_EQ(page_table_leaves(near), 0); /* looking makes none */
    CHECK(page_table_map(near, 0, 1, WRITABLE) && page_table_map(near, 1, 2, WRITABLE));
    CHECK_EQ(page_table_leaves(near), 1);
    CHECK(page_table_map(far, 0, 1, WRITABLE) && page_table_map(far, 1024, 2, WRITABLE));
    CHECK_EQ(page_table_leaves(far), 2);
    page_table_free(near);
    page_table_free(far);
}
TEST(a_page_can_be_mapped_again)
{
    struct page_table *t = empty_table();
    CHECK(page_table_map(t, 1, 5, WRITABLE));
    CHECK(page_table_map(t, 1, 10, READ_ONLY));
    CHECK_STR(hex(page_table_entry(t, 1)), "0xa001"); /* nothing is left of the first frame */
    CHECK_STR(try(t, 0x1000, WRITE), "PROTECTED");
    CHECK_EQ(page_table_leaves(t), 1);
    page_table_free(t);
}
TEST(two_pages_can_share_a_frame)
{
    struct page_table *t = empty_table();
    CHECK(page_table_map(t, 1, 5, WRITABLE));
    CHECK(page_table_map(t, 5000, 5, READ_ONLY));
    CHECK_STR(hex(physical_of(t, 0x1003)), hex(physical_of(t, 5000 << 12 | 3)));
    CHECK_STR(try(t, 0x1003, WRITE), "TRANSLATED");
    CHECK_STR(try(t, 5000 << 12 | 3, WRITE), "PROTECTED");
    page_table_free(t);
}
TEST(a_number_with_more_than_20_bits_is_refused)
{
    struct page_table *t = empty_table();
    CHECK(page_table_map(t, 1, 5, READ_ONLY));
    CHECK(!page_table_map(t, 1, 0x100000, WRITABLE));
    CHECK(!page_table_map(t, 1, 0xFFFFFFFF, WRITABLE));
    CHECK(!page_table_map(t, 0x100001, 6, WRITABLE));
    CHECK(!page_table_map(t, 0xFFFFFFFF, 6, WRITABLE));
    CHECK_STR(hex(page_table_entry(t, 1)), "0x5001");
    CHECK_EQ(page_table_leaves(t), 1);
    CHECK(page_table_map(t, 1, 0xFFFFF, READ_ONLY)); /* the largest that fits */
    CHECK_STR(hex(page_table_entry(t, 1)), "0xfffff001");
    page_table_free(t);
}
TEST(without_memory_for_a_second_table_nothing_changes)
{
    long held = heap.held;
    struct page_table *t = empty_table();
    CHECK(page_table_map(t, 1, 5, WRITABLE));
    heap.grants = 0;
    CHECK(!page_table_map(t, 1024, 6, WRITABLE));
    CHECK(page_table_map(t, 2, 6, WRITABLE)); /* its table is there already */
    heap.grants = -1;
    CHECK_STR(try(t, 1024 << 12, READ), "NOT_MAPPED");
    CHECK_EQ(page_table_leaves(t), 1);
    CHECK_STR(hex(physical_of(t, 0x1003)), "0x5003");
    CHECK(page_table_map(t, 1024, 6, WRITABLE));
    page_table_free(t);
    CHECK_EQ(heap.held, held);
}
TEST(without_memory_there_is_no_table)
{
    heap.grants = 0;
    struct page_table *t = page_table_new();
    heap.grants = -1;
    CHECK(t == NULL);
}
