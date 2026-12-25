#include "check.h"
#include "heap.h"

#pragma weak page_table_new
#pragma weak page_table_translate
#pragma weak page_table_free
enum access { READ, WRITE };
enum outcome { TRANSLATED, NOT_MAPPED, PROTECTED };
enum source { FROM_TLB, FROM_TABLE, NOWHERE };
struct page_table;
struct page_table *page_table_new(void);
enum outcome page_table_translate(const struct page_table *t, uint32_t address, enum access access, uint32_t *physical);
void page_table_free(struct page_table *t);
struct tlb;
struct tlb *tlb_new(struct page_table *t);
enum outcome tlb_translate(struct tlb *c, uint32_t address, enum access access, uint32_t *physical, enum source *source);
bool tlb_map(struct tlb *c, uint32_t page, uint32_t frame, bool writable);
void tlb_free(struct tlb *c);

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
static const char *const sources[] = { "FROM_TLB", "FROM_TABLE", "NOWHERE" };
static struct page_table *tables;
/* A cache in front of tables in which pages 1 to n have the frames 101 to 100 + n. */
static struct tlb *cache_with(uint32_t n)
{
    bool the_program_uses_page_tables_c = page_table_new && page_table_translate && page_table_free;
    CHECK(the_program_uses_page_tables_c);
    tables = page_table_new();
    CHECK(tables != NULL);
    struct tlb *c = tlb_new(tables);
    CHECK(c != NULL);
    for (uint32_t page = 1; page <= n; page++) CHECK(tlb_map(c, page, 100 + page, WRITABLE));
    return c;
}
/* Where a read of this address was found. The physical address has to be right. */
static const char *found(struct tlb *c, uint32_t address, uint32_t want)
{
    uint32_t physical = 0;
    enum source source = NOWHERE;
    CHECK_STR(outcomes[tlb_translate(c, address, READ, &physical, &source)], "TRANSLATED");
    CHECK_STR(hex(physical), hex(want));
    return sources[source];
}
static const char *try(struct tlb *c, uint32_t address, enum access access)
{
    uint32_t physical;
    enum source source;
    return outcomes[tlb_translate(c, address, access, &physical, &source)];
}
static void done(struct tlb *c)
{
    tlb_free(c);
    page_table_free(tables);
}

TEST(the_first_lookup_needs_the_tables_and_the_second_does_not)
{
    struct tlb *c = cache_with(1);
    CHECK_STR(found(c, 0x1003, 101 << 12 | 3), "FROM_TABLE");
    CHECK_STR(found(c, 0x1003, 101 << 12 | 3), "FROM_TLB");
    done(c);
}
TEST(all_bytes_of_a_page_share_one_entry)
{
    struct tlb *c = cache_with(2);
    CHECK_STR(found(c, 0x1000, 101 << 12), "FROM_TABLE");
    for (uint32_t offset = 0; offset < 4096; offset += 5) CHECK_STR(found(c, 0x1000 + offset, 101 << 12 | offset), "FROM_TLB");
    CHECK_STR(found(c, 0x1FFF, 101 << 12 | 0xFFF), "FROM_TLB");
    CHECK_STR(found(c, 0x2000, 102 << 12), "FROM_TABLE"); /* the next byte is on the next page */
    done(c);
}
TEST(four_pages_fit)
{
    struct tlb *c = cache_with(4);
    for (uint32_t page = 1; page <= 4; page++) CHECK_STR(found(c, page << 12, (100 + page) << 12), "FROM_TABLE");
    for (int round = 0; round < 3; round++)
        for (uint32_t page = 1; page <= 4; page++) CHECK_STR(found(c, page << 12, (100 + page) << 12), "FROM_TLB");
    done(c);
}
TEST(for_a_fifth_page_one_has_to_leave)
{
    struct tlb *c = cache_with(5);
    for (uint32_t page = 1; page <= 5; page++) found(c, page << 12, (100 + page) << 12);
    CHECK_STR(found(c, 5 << 12, 105 << 12), "FROM_TLB");
    for (int round = 0; round < 10; round++) {
        int hits = 0;
        for (uint32_t page = 1; page <= 5; page++) hits += found(c, page << 12, (100 + page) << 12) == sources[FROM_TLB];
        CHECK(hits <= 4);
    }
    done(c);
}
TEST(a_page_that_is_not_mapped_is_found_nowhere)
{
    struct tlb *c = cache_with(1);
    uint32_t physical;
    for (int i = 0; i < 2; i++) {
        enum source source = FROM_TLB;
        CHECK_STR(outcomes[tlb_translate(c, 0x2000, READ, &physical, &source)], "NOT_MAPPED");
        CHECK_STR(sources[source], "NOWHERE");
    }
    CHECK(tlb_map(c, 2, 7, WRITABLE)); /* and when it is mapped later, it is found */
    CHECK_STR(found(c, 0x2000, 0x7000), "FROM_TABLE");
    done(c);
}
TEST(an_empty_cache_knows_nothing_about_page_0)
{
    struct tlb *c = cache_with(0);
    CHECK_STR(try(c, 0x0010, READ), "NOT_MAPPED");
    CHECK(tlb_map(c, 0, 9, WRITABLE));
    CHECK_STR(found(c, 0x0010, 0x9010), "FROM_TABLE");
    CHECK_STR(found(c, 0x0010, 0x9010), "FROM_TLB");
    done(c);
}
TEST(a_new_mapping_replaces_the_one_in_the_cache)
{
    struct tlb *c = cache_with(3);
    for (uint32_t page = 1; page <= 3; page++) found(c, page << 12, (100 + page) << 12);
    CHECK(tlb_map(c, 1, 55, WRITABLE));
    found(c, 0x1003, 55 << 12 | 3);
    CHECK_STR(found(c, 0x1003, 55 << 12 | 3), "FROM_TLB");
    CHECK_STR(found(c, 0x2000, 102 << 12), "FROM_TLB"); /* the others are still there */
    CHECK_STR(found(c, 0x3000, 103 << 12), "FROM_TLB");
    done(c);
}
TEST(the_cache_does_not_allow_what_the_tables_forbid)
{
    struct tlb *c = cache_with(0);
    CHECK(tlb_map(c, 1, 5, READ_ONLY));
    CHECK_STR(try(c, 0x1000, WRITE), "PROTECTED");
    CHECK_STR(found(c, 0x1000, 0x5000), "FROM_TLB"); /* it was found, although not allowed */
    uint32_t physical;
    enum source source = NOWHERE;
    CHECK_STR(outcomes[tlb_translate(c, 0x1000, WRITE, &physical, &source)], "PROTECTED");
    CHECK_STR(sources[source], "FROM_TLB");
    done(c);
}
TEST(a_right_that_was_taken_away_is_gone)
{
    struct tlb *c = cache_with(1);
    CHECK_STR(try(c, 0x1000, WRITE), "TRANSLATED");
    CHECK_STR(try(c, 0x1000, WRITE), "TRANSLATED");
    CHECK(tlb_map(c, 1, 101, READ_ONLY));
    CHECK_STR(try(c, 0x1000, WRITE), "PROTECTED");
    CHECK_STR(try(c, 0x1000, READ), "TRANSLATED");
    CHECK(tlb_map(c, 1, 101, WRITABLE));
    CHECK_STR(try(c, 0x1000, WRITE), "TRANSLATED");
    done(c);
}
TEST(a_mapping_that_is_refused_changes_nothing)
{
    struct tlb *c = cache_with(1);
    found(c, 0x1000, 101 << 12);
    CHECK(!tlb_map(c, 1, 0x100000, READ_ONLY));
    found(c, 0x1000, 101 << 12);
    CHECK_STR(try(c, 0x1000, WRITE), "TRANSLATED");
    done(c);
}
TEST(it_always_agrees_with_the_tables)
{
    struct tlb *c = cache_with(0);
    uint32_t random = 1;
    for (int i = 0; i < 20000; i++) {
        random = random * 1103515245 + 12345;
        uint32_t page = random >> 16 & 7, address = page << 12 | (random >> 8 & 0xFFF);
        if ((random >> 20) % 4 == 0) CHECK(tlb_map(c, page, random >> 12, random >> 19 & 1));
        enum access access = random >> 21 & 1;
        uint32_t physical = 0, want = 0;
        enum source source;
        enum outcome mine = tlb_translate(c, address, access, &physical, &source), right = page_table_translate(tables, address, access, &want);
        CHECK_STR(outcomes[mine], outcomes[right]);
        CHECK_STR(hex(physical), hex(want));
    }
    done(c);
}
TEST(the_cache_frees_what_is_its_own)
{
    long held = heap.held;
    struct tlb *c = cache_with(5);
    for (uint32_t page = 1; page <= 5; page++) found(c, page << 12, (100 + page) << 12);
    tlb_free(c);
    uint32_t physical;
    CHECK_EQ(page_table_translate(tables, 0x1000, READ, &physical), TRANSLATED); /* the tables live on */
    page_table_free(tables);
    CHECK_EQ(heap.held, held);
}
