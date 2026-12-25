#include "check.h"

enum { MAX_SLOTS = 64 };
enum tag { NIL, INTEGER, REFERENCE };
struct value { enum tag tag; int64_t integer; uint32_t slot, generation; };
struct slot { struct value first, second; uint32_t generation; bool used, marked; };
struct heap { size_t capacity; struct slot slots[MAX_SLOTS]; };
struct collected { size_t live, reclaimed, free; };
bool collect(struct heap *h, const struct value *roots, size_t count, struct collected *result);

static struct heap h;
/* A, B, C and D are the pairs in slots 0 to 3. Each slot has another generation. */
static struct value to(unsigned char name) { return (struct value){ .tag = REFERENCE, .slot = name - 'A', .generation = 5 + (name - 'A') }; }
static struct value number(int64_t n) { return (struct value){ .tag = INTEGER, .integer = n }; }
static const struct value nil = { .tag = NIL };
static void set(unsigned char name, struct value first, struct value second)
{
    h.slots[name - 'A'] = (struct slot){ .first = first, .second = second, .generation = 5 + (name - 'A'), .used = true };
}
/* The graph of the mark step. */
static void graph(size_t capacity)
{
    h = (struct heap){ .capacity = capacity };
    set('A', to('B'), to('C'));
    set('B', to('C'), nil);
    set('C', to('A'), number(4));
    set('D', to('D'), nil);
}
/* The names of the pairs in the heap. No mark may be left. */
static const char *pairs(void)
{
    static char names[MAX_SLOTS + 1];
    size_t n = 0;
    for (size_t i = 0; i < h.capacity; i++) {
        bool a_mark_is_left = h.slots[i].used && h.slots[i].marked;
        CHECK(!a_mark_is_left);
        if (h.slots[i].used) names[n++] = (char)('A' + i);
    }
    names[n] = 0;
    return names;
}
/* Collects with these roots: "3 live, 1 reclaimed, 0 free". */
static const char *collected(const char *roots)
{
    static char text[100];
    struct value list[10];
    size_t n = 0;
    struct collected c = { 100, 100, 100 };
    for (; roots[n]; n++) list[n] = to(roots[n]);
    if (!collect(&h, list, n, &c)) return "invalid";
    snprintf(text, sizeof text, "%zu live, %zu reclaimed, %zu free", c.live, c.reclaimed, c.free);
    return text;
}

TEST(what_cannot_be_reached_is_freed)
{
    graph(4);
    CHECK_STR(collected("A"), "3 live, 1 reclaimed, 1 free");
    CHECK_STR(pairs(), "ABC");
}
TEST(a_second_collection_frees_nothing)
{
    graph(4);
    collected("A");
    CHECK_STR(collected("A"), "3 live, 0 reclaimed, 1 free");
    CHECK_STR(pairs(), "ABC");
}
TEST(without_roots_a_cycle_is_freed_too)
{
    graph(4);
    CHECK_STR(collected("AD"), "4 live, 0 reclaimed, 0 free");
    CHECK_STR(collected(""), "0 live, 4 reclaimed, 4 free");
    CHECK_STR(pairs(), "");
    CHECK_STR(collected(""), "0 live, 0 reclaimed, 4 free");
}
TEST(slots_that_were_free_before_are_not_reclaimed)
{
    graph(10);
    CHECK_STR(collected("B"), "3 live, 1 reclaimed, 7 free");
}
TEST(pairs_that_stay_do_not_change)
{
    graph(4);
    struct heap before = h;
    CHECK_STR(collected("A"), "3 live, 1 reclaimed, 1 free");
    for (int i = 0; i < 3; i++) {
        CHECK_EQ(h.slots[i].generation, before.slots[i].generation);
        CHECK_MEM(&h.slots[i].first, &before.slots[i].first, sizeof nil);
        CHECK_MEM(&h.slots[i].second, &before.slots[i].second, sizeof nil);
    }
}
TEST(a_pair_that_was_live_can_be_freed_later)
{
    graph(4);
    collected("AD");
    CHECK_STR(collected("D"), "1 live, 3 reclaimed, 3 free");
    CHECK_STR(pairs(), "D");
}
TEST(a_child_that_was_attached_later_stays)
{
    graph(4);
    collected("AD");
    h.slots[1].second = to('D'); /* B refers to D now */
    CHECK_STR(collected("A"), "4 live, 0 reclaimed, 0 free");
    CHECK_STR(pairs(), "ABCD");
}
TEST(an_invalid_reference_frees_nothing)
{
    graph(5);
    CHECK_STR(collected("AE"), "invalid");
    CHECK_STR(pairs(), "ABCD");
    h.slots[2].second = to('E'); /* C refers to a free slot */
    CHECK_STR(collected("D"), "1 live, 3 reclaimed, 4 free"); /* and nobody comes to C */
}
TEST(a_collection_that_failed_does_not_disturb_the_next)
{
    graph(5);
    CHECK_STR(collected("AE"), "invalid");
    CHECK_STR(collected("D"), "1 live, 3 reclaimed, 4 free");
}
TEST(every_second_pair_of_a_full_heap_is_freed)
{
    h = (struct heap){ .capacity = MAX_SLOTS };
    for (int i = 0; i < MAX_SLOTS; i++) set((char)('A' + i), number(i), i < 2 ? nil : to((char)('A' + i - 2)));
    CHECK_STR(collected((char[]){ 'A' + 62, 0 }), "32 live, 32 reclaimed, 32 free");
    for (int i = 0; i < MAX_SLOTS; i++) CHECK_EQ(h.slots[i].used, i % 2 == 0);
}
