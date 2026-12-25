#include "check.h"

#pragma weak heap_init
#pragma weak pair_new
#pragma weak pair_at
enum { MAX_SLOTS = 64, MAX_ROOTS = 64 };
enum tag { NIL, INTEGER, REFERENCE };
struct value { enum tag tag; int64_t integer; uint32_t slot, generation; };
struct slot { struct value first, second; uint32_t generation; bool used, marked; };
struct heap { size_t capacity; struct slot slots[MAX_SLOTS]; };
struct runtime { struct heap heap; struct value roots[MAX_ROOTS]; size_t depth; };
struct tree { const struct tree *left, *right; int64_t number; };
void heap_init(struct heap *h, size_t capacity);
bool pair_new(struct heap *h, struct value first, struct value second, struct value *made);
struct slot *pair_at(struct heap *h, struct value v);
bool build(struct runtime *r, const struct tree *t, struct value *made);

static struct runtime r;
static void runtime(size_t slots)
{
    bool the_program_uses_handles_c = heap_init && pair_new && pair_at;
    CHECK(the_program_uses_handles_c);
    memset(&r, 0xA5, sizeof r); /* what lies beyond the depth is no root */
    heap_init(&r.heap, slots);
    r.depth = 0;
}
/* Trees are written as in the exercise: "((1,2),(3,4))". */
static const struct tree *part(const char **text)
{
    static struct tree all[200];
    static int used;
    struct tree *t = &all[used++ % 200];
    *t = (struct tree){ 0 };
    if (**text == '(') {
        ++*text;
        t->left = part(text);
        ++*text; /* , */
        t->right = part(text);
        ++*text; /* ) */
    } else t->number = strtol(*text, (char **)text, 10);
    return t;
}
static const struct tree *tree(const char *text) { return part(&text); }
static void show(char *to, size_t size, struct value v)
{
    size_t n = strlen(to);
    if (v.tag == INTEGER) { snprintf(to + n, size - n, "%jd", (intmax_t)v.integer); return; }
    struct slot *s = pair_at(&r.heap, v);
    if (s == NULL) { snprintf(to + n, size - n, v.tag == NIL ? "nil" : "lost"); return; }
    snprintf(to + n, size - n, "(");
    show(to, size, s->first);
    strncat(to, ",", size - strlen(to) - 1);
    show(to, size, s->second);
    strncat(to, ")", size - strlen(to) - 1);
}
/* A value as such a text. A pair that is gone shows as "lost". */
static const char *shown(struct value v)
{
    static char text[4][2000];
    static int next;
    char *to = text[next++ % 4];
    to[0] = 0;
    show(to, sizeof text[0], v);
    return to;
}
/* Builds it and shows what came out. "full" when that is refused. */
static const char *built(const char *text)
{
    struct value made = { .tag = NIL };
    return build(&r, tree(text), &made) ? shown(made) : "full";
}
static size_t used_slots(void)
{
    size_t n = 0;
    for (size_t i = 0; i < r.heap.capacity; i++) n += r.heap.slots[i].used;
    return n;
}

TEST(a_number_needs_no_slot)
{
    runtime(1);
    CHECK_STR(built("7"), "7");
    CHECK_EQ(used_slots(), 0);
}
TEST(a_pair_of_two_numbers)
{
    runtime(1);
    CHECK_STR(built("(1,2)"), "(1,2)");
}
TEST(both_children_live_until_their_parent_does)
{
    runtime(3);
    CHECK_STR(built("((1,2),(3,4))"), "((1,2),(3,4))");
    CHECK_EQ(r.depth, 0);
}
TEST(with_one_slot_too_few_it_is_refused)
{
    runtime(2);
    CHECK_STR(built("((1,2),3)"), "((1,2),3)");
    CHECK_STR(built("((1,2),(3,4))"), "full");
    CHECK_EQ(r.depth, 0);
}
TEST(what_a_refused_tree_leaves_is_garbage)
{
    runtime(3);
    CHECK_STR(built("((1,2),((3,4),(5,6)))"), "full");
    CHECK_STR(built("((1,2),(3,4))"), "((1,2),(3,4))");
}
TEST(there_is_a_collection_before_every_pair)
{
    runtime(10);
    struct value garbage;
    for (int i = 0; i < 5; i++) CHECK(pair_new(&r.heap, (struct value){ .tag = NIL }, (struct value){ .tag = NIL }, &garbage));
    CHECK_STR(built("(1,2)"), "(1,2)");
    CHECK_EQ(used_slots(), 1);
    CHECK_STR(built("((1,2),(3,4))"), "((1,2),(3,4))");
    CHECK_EQ(used_slots(), 3);
}
TEST(an_older_root_stays)
{
    runtime(4);
    CHECK(build(&r, tree("(8,9)"), &r.roots[0]));
    r.depth = 1;
    CHECK_STR(built("((1,2),(3,4))"), "((1,2),(3,4))");
    CHECK_STR(built("((1,2),((3,4),5))"), "full");
    CHECK_EQ(r.depth, 1);
    CHECK_STR(shown(r.roots[0]), "(8,9)");
}
TEST(a_tree_can_lean_to_either_side)
{
    runtime(6);
    CHECK_STR(built("((((((1,2),3),4),5),6),7)"), "((((((1,2),3),4),5),6),7)");
    CHECK_STR(built("(1,(2,(3,(4,(5,(6,7))))))"), "(1,(2,(3,(4,(5,(6,7))))))");
    CHECK_STR(built("((1,2),((3,4),((5,6),7)))"), "((1,2),((3,4),((5,6),7)))");
}
TEST(a_larger_tree_fits_exactly)
{
    static const char *big = "((((1,2),(3,4)),((5,6),(7,8))),(((9,10),(11,12)),((13,14),(15,16))))";
    runtime(15);
    CHECK_STR(built(big), big);
    CHECK_STR(built(big), big); /* the first one is garbage now */
    runtime(14);
    CHECK_STR(built(big), "full");
    CHECK_EQ(r.depth, 0);
}
TEST(a_full_root_stack_is_no_accident)
{
    runtime(10);
    struct value old;
    CHECK(build(&r, tree("(8,9)"), &old));
    for (int i = 0; i < MAX_ROOTS; i++) r.roots[i] = old;
    r.depth = MAX_ROOTS;
    CHECK_STR(built("((1,2),(3,4))"), "full");
    CHECK_EQ(r.depth, MAX_ROOTS);
    CHECK_STR(shown(r.roots[MAX_ROOTS - 1]), "(8,9)");
}
