#include "check.h"
#include "heap.h"

struct machine { uint16_t r[4]; unsigned pc; uint16_t data[256]; };
enum status { PROGRESS, HALTED, FAULT };
enum effect { NO_EFFECT, REGISTER, MEMORY, BRANCH };
struct trace { enum effect effect; unsigned where; uint16_t value; };
struct retired { enum status status; unsigned pc; uint16_t word; struct trace trace; };
bool follow(struct machine *m, const uint16_t *program, size_t count, const struct retired *r);

static struct machine m;
static const uint16_t *program;
static size_t count;
/* A program ends where memory ends, so that a look behind it is noticed. */
#define PROGRAM(...) load((uint16_t[]){ __VA_ARGS__ }, sizeof (uint16_t[]){ __VA_ARGS__ })
static void load(const uint16_t *words, size_t bytes)
{
    program = at_the_edge(words, bytes);
    count = bytes / 2;
    m = (struct machine){ 0 };
}
/* Whether your function agrees when this has retired. The sequential CPU goes on by one. */
static bool follows(enum status s, unsigned pc, uint16_t word, enum effect e, unsigned where, uint16_t value)
{
    struct retired r = { s, pc, word, { e, where, value } };
    return follow(&m, program, count, &r);
}
/* The same, but the sequential CPU stays where it is. */
static bool agrees(enum status s, unsigned pc, uint16_t word, enum effect e, unsigned where, uint16_t value)
{
    struct machine before = m;
    bool result = follows(s, pc, word, e, where, value);
    m = before;
    return result;
}

TEST(both_do_the_same_in_a_whole_program)
{
    PROGRAM(0x1007, 0x4003, 0x3403, 0x2500, 0x5410, 0x0000, 0xf000);
    CHECK(follows(PROGRESS, 0, 0x1007, REGISTER, 0, 7));
    CHECK(follows(PROGRESS, 1, 0x4003, MEMORY, 3, 7));
    CHECK(follows(PROGRESS, 2, 0x3403, REGISTER, 1, 7));
    CHECK(follows(PROGRESS, 3, 0x2500, REGISTER, 1, 14));
    CHECK(follows(PROGRESS, 4, 0x5410, BRANCH, 5, 0));
    CHECK(follows(PROGRESS, 5, 0x0000, NO_EFFECT, 0, 0));
    CHECK(follows(HALTED, 6, 0xf000, NO_EFFECT, 0, 0));
}
TEST(the_sequential_cpu_goes_on_by_one)
{
    PROGRAM(0x1007, 0x4003, 0xf000);
    follows(PROGRESS, 0, 0x1007, REGISTER, 0, 7);
    CHECK_EQ(m.pc, 1);
    CHECK_EQ(m.r[0], 7);
    CHECK_EQ(m.data[3], 0);
    follows(PROGRESS, 1, 0x4003, MEMORY, 3, 7);
    CHECK_EQ(m.pc, 2);
    CHECK_EQ(m.data[3], 7);
}
TEST(another_value_is_a_difference)
{
    PROGRAM(0x1007);
    CHECK(agrees(PROGRESS, 0, 0x1007, REGISTER, 0, 7));
    CHECK(!agrees(PROGRESS, 0, 0x1007, REGISTER, 0, 8));
}
TEST(another_register_is_a_difference)
{
    PROGRAM(0x1407);
    CHECK(agrees(PROGRESS, 0, 0x1407, REGISTER, 1, 7));
    CHECK(!agrees(PROGRESS, 0, 0x1407, REGISTER, 2, 7));
}
TEST(a_store_of_zero_to_a_zero_is_compared_too)
{
    PROGRAM(0x4003);
    CHECK(agrees(PROGRESS, 0, 0x4003, MEMORY, 3, 0));
    CHECK(!agrees(PROGRESS, 0, 0x4003, MEMORY, 4, 0));
    CHECK(!agrees(PROGRESS, 0, 0x4003, NO_EFFECT, 3, 0));
}
TEST(the_same_word_from_another_place_is_a_difference)
{
    PROGRAM(0x1407, 0x1407, 0xf000);
    CHECK(agrees(PROGRESS, 0, 0x1407, REGISTER, 1, 7));
    CHECK(!agrees(PROGRESS, 1, 0x1407, REGISTER, 1, 7));
}
TEST(another_word_with_the_same_effect_is_a_difference)
{
    PROGRAM(0x1400);
    CHECK(agrees(PROGRESS, 0, 0x1400, REGISTER, 1, 0));
    CHECK(!agrees(PROGRESS, 0, 0x3400, REGISTER, 1, 0));
}
TEST(a_branch_that_went_the_other_way_is_a_difference)
{
    PROGRAM(0x5003, 0x5403, 0x0000, 0xf000);
    m.r[1] = 1;
    CHECK(agrees(PROGRESS, 0, 0x5003, BRANCH, 3, 1));
    CHECK(!agrees(PROGRESS, 0, 0x5003, BRANCH, 1, 0));
    m.pc = 1;
    CHECK(agrees(PROGRESS, 1, 0x5403, BRANCH, 2, 0));
    CHECK(!agrees(PROGRESS, 1, 0x5403, BRANCH, 3, 1));
}
TEST(both_have_to_stop_for_the_same_reason)
{
    PROGRAM(0xf000, 0xffff, 0x0000);
    CHECK(agrees(HALTED, 0, 0xf000, NO_EFFECT, 0, 0));
    CHECK(!agrees(PROGRESS, 0, 0xf000, NO_EFFECT, 0, 0));
    CHECK(!agrees(FAULT, 0, 0xf000, NO_EFFECT, 0, 0));
    m.pc = 1;
    CHECK(agrees(FAULT, 1, 0xffff, NO_EFFECT, 0, 0));
    CHECK(!agrees(HALTED, 1, 0xffff, NO_EFFECT, 0, 0));
    m.pc = 2;
    CHECK(agrees(PROGRESS, 2, 0x0000, NO_EFFECT, 0, 0));
    CHECK(!agrees(FAULT, 2, 0x0000, NO_EFFECT, 0, 0));
}
TEST(a_fault_has_a_place)
{
    PROGRAM(0x0000);
    m.pc = 200;
    CHECK(agrees(FAULT, 200, 0, NO_EFFECT, 0, 0));
    CHECK(!agrees(FAULT, 1, 0, NO_EFFECT, 0, 0));
}
TEST(what_has_no_meaning_is_not_compared)
{
    PROGRAM(0x0000, 0xffff);
    CHECK(agrees(PROGRESS, 0, 0x0000, NO_EFFECT, 5, 6));
    m.pc = 1;
    CHECK(agrees(FAULT, 1, 0x1234, REGISTER, 1, 7));
}
