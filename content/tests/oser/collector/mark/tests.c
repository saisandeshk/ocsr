#include "check.h"

enum { MAX_SLOTS = 64 };
enum tag { NIL, INTEGER, REFERENCE };
struct value { enum tag tag; int64_t integer; uint32_t slot, generation; };
struct slot { struct value first, second; uint32_t generation; bool used, marked; };
struct heap { size_t capacity; struct slot slots[MAX_SLOTS]; };
bool mark(struct heap *h, const struct value *roots, size_t count, size_t *found);

static struct heap h;
/* A, B, C and D are the pairs in slots 0 to 3. Each slot has another generation. */
static struct value to(unsigned char name) { return (struct value){ .tag = REFERENCE, .slot = name - 'A', .generation = 5 + (name - 'A') }; }
static struct value number(int64_t n) { return (struct value){ .tag = INTEGER, .integer = n }; }
static const struct value nil = { .tag = NIL };
static void set(unsigned char name, struct value first, struct value second)
{
    h.slots[name - 'A'] = (struct slot){ .first = first, .second = second, .generation = 5 + (name - 'A'), .used = true };
}
/* The graph of the exercise. */
static void graph(void)
{
    h = (struct heap){ .capacity = 5 };
    set('A', to('B'), to('C'));
    set('B', to('C'), nil);
    set('C', to('A'), number(4));
    set('D', to('D'), nil);
}
/* The names of the marked pairs. "invalid" when mark says so. */
static const char *reached(const struct value *roots, size_t count)
{
    static char names[MAX_SLOTS + 1];
    size_t found = 1000, n = 0;
    for (size_t i = 0; i < MAX_SLOTS; i++) h.slots[i].marked = false;
    if (!mark(&h, roots, count, &found)) return "invalid";
    for (size_t i = 0; i < MAX_SLOTS; i++) if (h.slots[i].marked) names[n++] = (char)('A' + i);
    names[n] = 0;
    CHECK_EQ(found, n);
    return names;
}
static const char *from(const char *roots)
{
    struct value list[10];
    size_t n = 0;
    for (; roots[n]; n++) list[n] = to(roots[n]);
    return reached(list, n);
}

TEST(a_pair_without_children_is_marked)
{
    h = (struct heap){ .capacity = 4 };
    set('A', number(1), nil);
    set('B', number(2), nil);
    CHECK_STR(from("B"), "B");
}
TEST(children_and_their_children_are_reached)
{
    h = (struct heap){ .capacity = 4 };
    set('A', number(1), to('C'));
    set('B', number(2), nil);
    set('C', to('D'), number(3));
    set('D', nil, nil);
    CHECK_STR(from("A"), "ACD");
}
TEST(the_graph_of_the_exercise)
{
    graph();
    CHECK_STR(from("AB"), "ABC");
}
TEST(without_roots_nothing_is_reached)
{
    graph();
    CHECK_STR(from(""), "");
}
TEST(a_cycle_is_reached_from_each_of_its_pairs)
{
    graph();
    CHECK_STR(from("B"), "ABC");
    CHECK_STR(from("C"), "ABC");
}
TEST(a_pair_can_refer_to_itself)
{
    graph();
    CHECK_STR(from("D"), "D");
    CHECK_STR(from("DA"), "ABCD");
}
TEST(nil_and_numbers_lead_nowhere)
{
    graph();
    CHECK_STR(reached((struct value[]){ nil, number(0), number(3) }, 3), "");
    set('C', to('A'), number(3)); /* 3 is also the slot of D */
    CHECK_STR(from("A"), "ABC");
    CHECK_STR(reached((struct value[]){ number(1), to('D'), nil }, 3), "D");
}
TEST(the_same_child_twice_is_found_once)
{
    h = (struct heap){ .capacity = 4 };
    set('A', to('B'), to('B'));
    set('B', nil, nil);
    CHECK_STR(from("A"), "AB");
}
TEST(a_thousand_roots_can_be_the_same)
{
    graph();
    struct value roots[1000];
    for (int i = 0; i < 1000; i++) roots[i] = to('B');
    CHECK_STR(reached(roots, 1000), "ABC");
}
TEST(all_pairs_can_be_in_one_chain)
{
    for (int backward = 0; backward < 2; backward++) {
        h = (struct heap){ .capacity = MAX_SLOTS };
        for (int i = 0; i < MAX_SLOTS; i++) {
            int next = backward ? i - 1 : i + 1;
            set((char)('A' + i), number(i), next < 0 || next == MAX_SLOTS ? nil : to((char)('A' + next)));
        }
        CHECK_EQ(strlen(from(backward ? (char[]){ 'A' + 63, 0 } : "A")), 64);
    }
}
TEST(many_references_to_every_pair)
{
    /* Each pair refers to the next two, so there are two ways to almost all of them. */
    h = (struct heap){ .capacity = MAX_SLOTS };
    for (int i = 0; i < MAX_SLOTS; i++) set((char)('A' + i), to((char)('A' + (i + 1) % 64)), to((char)('A' + (i + 2) % 64)));
    CHECK_EQ(strlen(from("AAA")), 64);
}
TEST(an_invalid_reference_stops_it)
{
    graph();
    CHECK_STR(from("A"), "ABC");
    struct value old = to('B');
    old.generation--;
    CHECK_STR(reached(&old, 1), "invalid");
    CHECK_STR(from("E"), "invalid"); /* a free slot */
    CHECK_STR(from("F"), "invalid"); /* outside the heap */
    struct value wild = to('A');
    wild.slot = 1000000;
    CHECK_STR(reached(&wild, 1), "invalid");
}
TEST(an_invalid_reference_in_a_pair_stops_it_too)
{
    graph();
    struct value old = to('D');
    old.generation--;
    set('C', to('A'), old);
    CHECK_STR(from("A"), "invalid");
    CHECK_STR(from("D"), "D"); /* nobody comes to C */
}
TEST(only_the_marks_change)
{
    graph();
    struct heap before = h;
    CHECK_STR(from("AD"), "ABCD");
    for (int i = 0; i < 5; i++) {
        struct slot *a = &before.slots[i], *b = &h.slots[i];
        CHECK_EQ(b->used, a->used);
        CHECK_EQ(b->generation, a->generation);
        CHECK_MEM(&b->first, &a->first, sizeof a->first);
        CHECK_MEM(&b->second, &a->second, sizeof a->second);
    }
}
