#include "check.h"

struct registers { uint16_t r[4]; unsigned pc; };
struct control { unsigned x, y, to; bool write, copy_y; };
struct reads { uint16_t x, y; };
struct reads tick(struct registers *r, struct control c);

static struct registers r;
static void set(uint16_t r0, uint16_t r1, uint16_t r2, uint16_t r3) { r = (struct registers){ { r0, r1, r2, r3 }, 0 }; }
/* All registers and the PC: "0 3 5 0 pc 1". */
static const char *now(void)
{
    static char text[60];
    snprintf(text, sizeof text, "%u %u %u %u pc %u", r.r[0], r.r[1], r.r[2], r.r[3], r.pc);
    return text;
}
/* One tick that adds, copies or writes nothing, and what it read: "3 5". */
static const char *read_by(struct control c)
{
    static char text[20];
    struct reads got = tick(&r, c);
    snprintf(text, sizeof text, "%u %u", got.x, got.y);
    return text;
}
static struct control add(unsigned x, unsigned y, unsigned to) { return (struct control){ x, y, to, true, false }; }
static struct control copy(unsigned y, unsigned to) { return (struct control){ 0, y, to, true, true }; }

TEST(the_sum_goes_to_its_register)
{
    set(0, 3, 5, 0);
    CHECK_STR(read_by(add(1, 2, 3)), "3 5");
    CHECK_STR(now(), "0 3 5 8 pc 1");
}
TEST(a_register_can_be_read_and_written_in_one_tick)
{
    set(0, 3, 5, 0);
    CHECK_STR(read_by(add(1, 2, 1)), "3 5");
    CHECK_STR(now(), "0 8 5 0 pc 1");
    CHECK_STR(read_by(add(1, 2, 0)), "8 5"); /* the next tick sees the new value */
    CHECK_STR(now(), "13 8 5 0 pc 2");
}
TEST(it_can_be_the_second_operand_too)
{
    set(0, 3, 5, 0);
    CHECK_STR(read_by(add(1, 2, 2)), "3 5");
    CHECK_STR(now(), "0 3 8 0 pc 1");
}
TEST(it_can_be_all_three)
{
    set(1, 2, 3, 7);
    CHECK_STR(read_by(add(3, 3, 3)), "7 7");
    CHECK_STR(now(), "1 2 3 14 pc 1");
}
TEST(the_second_operand_can_be_copied)
{
    set(1, 2, 3, 4);
    CHECK_STR(read_by(copy(2, 0)), "1 3");
    CHECK_STR(now(), "3 2 3 4 pc 1");
    tick(&r, copy(3, 3));
    CHECK_STR(now(), "3 2 3 4 pc 2");
}
TEST(without_a_write_only_the_pc_changes)
{
    set(1, 2, 3, 4);
    CHECK_STR(read_by((struct control){ .x = 1, .y = 2, .to = 3 }), "2 3");
    CHECK_STR(now(), "1 2 3 4 pc 1");
    CHECK_STR(read_by((struct control){ .x = 3, .y = 0, .to = 0, .copy_y = true }), "4 1");
    CHECK_STR(now(), "1 2 3 4 pc 2");
}
TEST(a_sum_wraps_around)
{
    set(0xffff, 2, 0, 0);
    tick(&r, add(0, 1, 0));
    CHECK_STR(now(), "1 2 0 0 pc 1");
}
TEST(the_pc_can_go_beyond_a_byte)
{
    set(0, 1, 0, 0);
    for (int i = 0; i < 300; i++) tick(&r, add(0, 1, 0));
    CHECK_STR(now(), "300 1 0 0 pc 300");
}
TEST(all_registers_in_all_places)
{
    for (unsigned i = 0; i < 256; i++) {
        struct control c = { i & 3, i >> 2 & 3, i >> 4 & 3, i >> 6 & 1, i >> 7 & 1 };
        set(1, 20, 300, 4000);
        struct registers want = r;
        if (c.write) want.r[c.to] = (uint16_t)(c.copy_y ? r.r[c.y] : r.r[c.x] + r.r[c.y]);
        struct reads got = tick(&r, c);
        CHECK_EQ(got.x, ((uint16_t[]){ 1, 20, 300, 4000 })[c.x]);
        CHECK_EQ(got.y, ((uint16_t[]){ 1, 20, 300, 4000 })[c.y]);
        for (int k = 0; k < 4; k++) CHECK_EQ(r.r[k], want.r[k]);
        CHECK_EQ(r.pc, 1);
    }
}
