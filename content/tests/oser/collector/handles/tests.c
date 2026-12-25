#include "check.h"

enum { MAX_SLOTS = 64 };
enum tag { NIL, INTEGER, REFERENCE };
struct value { enum tag tag; int64_t integer; uint32_t slot, generation; };
struct slot { struct value first, second; uint32_t generation; bool used, marked; };
struct heap { size_t capacity; struct slot slots[MAX_SLOTS]; };
void heap_init(struct heap *h, size_t capacity);
bool pair_new(struct heap *h, struct value first, struct value second, struct value *made);
struct slot *pair_at(struct heap *h, struct value v);
bool pair_release(struct heap *h, struct value v);

static struct heap h;
static const struct value nil = { .tag = NIL };
static struct value number(int64_t n) { return (struct value){ .tag = INTEGER, .integer = n }; }
static void empty_heap(size_t capacity)
{
    memset(&h, 0xA5, sizeof h);
    heap_init(&h, capacity);
}
static struct value pair(struct value first, struct value second)
{
    struct value made = { .tag = NIL };
    CHECK(pair_new(&h, first, second, &made));
    CHECK_EQ(made.tag, REFERENCE);
    return made;
}
/* The pair of a reference as text: "(7,nil)". */
static const char *shown(struct value v)
{
    static char text[100];
    struct slot *s = pair_at(&h, v);
    if (s == NULL) return "not valid";
    size_t used = 0;
    for (int i = 0; i < 2; i++) {
        struct value field = i ? s->second : s->first;
        used += snprintf(text + used, sizeof text - used, "%s", i ? "," : "(");
        if (field.tag == INTEGER) used += snprintf(text + used, sizeof text - used, "%jd", (intmax_t)field.integer);
        else used += snprintf(text + used, sizeof text - used, field.tag == NIL ? "nil" : "a pair");
    }
    snprintf(text + used, sizeof text - used, ")");
    return text;
}

TEST(a_pair_holds_two_values)
{
    empty_heap(4);
    struct value a = pair(number(7), nil), b = pair(number(-3), a);
    CHECK_STR(shown(a), "(7,nil)");
    CHECK_STR(shown(b), "(-3,a pair)");
}
TEST(zero_is_a_number_and_not_nil)
{
    empty_heap(4);
    CHECK_STR(shown(pair(number(0), nil)), "(0,nil)");
    CHECK_STR(shown(pair(nil, number(0))), "(nil,0)");
}
TEST(a_new_pair_takes_the_lowest_free_slot)
{
    empty_heap(4);
    struct value a = pair(nil, nil), b = pair(nil, nil), c = pair(nil, nil);
    CHECK_EQ(a.slot, 0);
    CHECK_EQ(b.slot, 1);
    CHECK_EQ(c.slot, 2);
    CHECK(pair_release(&h, b));
    CHECK(pair_release(&h, a));
    CHECK_EQ(pair(nil, nil).slot, 0);
    CHECK_EQ(pair(nil, nil).slot, 1);
    CHECK_EQ(pair(nil, nil).slot, 3);
}
TEST(a_full_heap_has_room_again_after_a_release)
{
    empty_heap(2);
    struct value a = pair(number(1), nil), b = pair(number(2), nil), c;
    CHECK(!pair_new(&h, nil, nil, &c));
    CHECK_STR(shown(a), "(1,nil)");
    CHECK(pair_release(&h, a));
    CHECK(pair_new(&h, number(3), nil, &c));
    CHECK_STR(shown(c), "(3,nil)");
    CHECK_STR(shown(b), "(2,nil)");
}
TEST(all_slots_can_be_used)
{
    empty_heap(MAX_SLOTS);
    struct value all[MAX_SLOTS], more;
    for (int i = 0; i < MAX_SLOTS; i++) all[i] = pair(number(i), nil);
    CHECK(!pair_new(&h, nil, nil, &more));
    for (int i = 0; i < MAX_SLOTS; i++) CHECK_EQ(pair_at(&h, all[i])->first.integer, i);
}
TEST(a_reference_is_not_valid_after_a_release)
{
    empty_heap(4);
    struct value a = pair(number(7), nil);
    CHECK(pair_release(&h, a));
    CHECK_STR(shown(a), "not valid");
    CHECK(!pair_release(&h, a));
}
TEST(an_old_reference_does_not_see_the_next_pair_in_its_slot)
{
    empty_heap(4);
    struct value old = pair(number(7), nil);
    CHECK(pair_release(&h, old));
    struct value now = pair(number(9), nil);
    CHECK_EQ(now.slot, old.slot);
    CHECK_STR(shown(old), "not valid");
    CHECK(!pair_release(&h, old));
    CHECK_STR(shown(now), "(9,nil)");
}
TEST(no_generation_comes_back)
{
    empty_heap(1);
    static struct value old[1000];
    for (int i = 0; i < 1000; i++) {
        old[i] = pair(number(i), nil);
        CHECK(pair_release(&h, old[i]));
    }
    struct value now = pair(number(1000), nil);
    for (int i = 0; i < 1000; i++) CHECK(pair_at(&h, old[i]) == NULL);
    CHECK_STR(shown(now), "(1000,nil)");
}
TEST(only_the_tag_makes_a_reference)
{
    empty_heap(4);
    struct value a = pair(number(7), nil), other = a;
    other.tag = INTEGER; /* it could name the slot, but it is the number 0 */
    CHECK_STR(shown(other), "not valid");
    CHECK(!pair_release(&h, other));
    other.tag = NIL;
    CHECK_STR(shown(other), "not valid");
    CHECK_STR(shown(a), "(7,nil)");
}
TEST(a_slot_outside_the_heap_is_not_valid)
{
    empty_heap(2);
    struct value a = pair(nil, nil), wild = a;
    static const uint32_t outside[] = { 2, 63, 64, 1000000, UINT32_MAX };
    for (int i = 0; i < 5; i++) {
        wild.slot = outside[i];
        CHECK_STR(shown(wild), "not valid");
        CHECK(!pair_release(&h, wild));
    }
}
TEST(two_pairs_can_refer_to_each_other)
{
    empty_heap(4);
    struct value a = pair(number(1), nil), b = pair(number(2), a);
    CHECK(pair_at(&h, a) != NULL);
    pair_at(&h, a)->second = b;
    CHECK_STR(shown(pair_at(&h, a)->second), "(2,a pair)");
    CHECK_STR(shown(pair_at(&h, b)->second), "(1,a pair)");
}
