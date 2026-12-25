#include "check.h"

void full_add(bool a, bool b, bool carry_in, bool *sum, bool *carry_out);
uint16_t add16(uint16_t a, uint16_t b, bool carry_in, bool *carry_out);
uint16_t alu(uint16_t a, uint16_t b, bool copy_b);

/* A column as text: "sum 1, carry 0". */
static const char *column(bool a, bool b, bool c)
{
    static char text[30];
    bool sum = !a, carry = !b;
    full_add(a, b, c, &sum, &carry);
    snprintf(text, sizeof text, "sum %d, carry %d", sum, carry);
    return text;
}
/* A sum as the Workshop tests print it: "0100 0". */
static const char *added(uint16_t a, uint16_t b, bool c)
{
    static char text[30];
    bool carry = !c;
    uint16_t sum = add16(a, b, c, &carry);
    snprintf(text, sizeof text, "%04x %d", sum, carry);
    return text;
}

TEST(one_set_bit_gives_a_sum)
{
    CHECK_STR(column(0, 0, 0), "sum 0, carry 0");
    CHECK_STR(column(1, 0, 0), "sum 1, carry 0");
    CHECK_STR(column(0, 1, 0), "sum 1, carry 0");
    CHECK_STR(column(0, 0, 1), "sum 1, carry 0");
}
TEST(two_set_bits_give_a_carry)
{
    CHECK_STR(column(1, 1, 0), "sum 0, carry 1");
    CHECK_STR(column(1, 0, 1), "sum 0, carry 1");
    CHECK_STR(column(0, 1, 1), "sum 0, carry 1");
}
TEST(three_set_bits_give_both)
{
    CHECK_STR(column(1, 1, 1), "sum 1, carry 1");
}
TEST(without_a_carry_each_column_is_on_its_own)
{
    CHECK_STR(added(0x0000, 0x0000, 0), "0000 0");
    CHECK_STR(added(0x5050, 0x0a0a, 0), "5a5a 0");
}
TEST(a_carry_moves_into_the_next_column)
{
    CHECK_STR(added(0x0001, 0x0001, 0), "0002 0");
    CHECK_STR(added(0x0003, 0x0001, 0), "0004 0");
    CHECK_STR(added(0x00ff, 0x0001, 0), "0100 0");
    CHECK_STR(added(0x7fff, 0x0001, 0), "8000 0");
}
TEST(the_last_carry_leaves_the_word)
{
    CHECK_STR(added(0xffff, 0x0001, 0), "0000 1");
    CHECK_STR(added(0x8001, 0x8002, 0), "0003 1");
    CHECK_STR(added(0xffff, 0xffff, 0), "fffe 1");
}
TEST(a_carry_can_come_in)
{
    CHECK_STR(added(0x0000, 0x0000, 1), "0001 0");
    CHECK_STR(added(0xffff, 0x0000, 1), "0000 1");
    CHECK_STR(added(0xffff, 0xffff, 1), "ffff 1");
}
TEST(all_numbers_with_some_others)
{
    static const uint16_t some[] = { 0, 1, 0x00ff, 0x5555, 0x7fff, 0x8000, 0xaaaa, 0xffff };
    for (uint32_t a = 0; a < 65536; a++) for (int i = 0; i < 16; i++) {
        bool carry = false;
        uint32_t want = a + some[i % 8] + i / 8, got = add16((uint16_t)a, some[i % 8], i / 8, &carry);
        if (carry) got |= 0x10000;
        CHECK_EQ(got, want);
    }
}
TEST(the_selector_gives_the_sum_or_the_second_operand)
{
    CHECK_EQ(alu(0xffff, 0x0001, false), 0x0000);
    CHECK_EQ(alu(0xffff, 0x0001, true), 0x0001);
    CHECK_EQ(alu(3, 4, false), 7);
    CHECK_EQ(alu(3, 4, true), 4);
    CHECK_EQ(alu(0x1234, 0, true), 0);
}
