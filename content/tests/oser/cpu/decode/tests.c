#include "check.h"

enum op { NOP, LDI, ADD, LD, ST, JZ, HALT };
struct instruction { enum op op; unsigned x, y, n; };
bool decode(uint16_t word, struct instruction *to);
uint16_t encode(struct instruction i);

/* An instruction as in the table: "LDI r1 7". "none" when the word is no instruction. */
static const char *decoded(uint16_t word)
{
    static char text[40];
    struct instruction i;
    memset(&i, 0xA5, sizeof i);
    if (!decode(word, &i)) return "none";
    switch (i.op) {
    case NOP: return "NOP";
    case HALT: return "HALT";
    case ADD: snprintf(text, sizeof text, "ADD r%u r%u", i.x, i.y); return text;
    case LDI: case LD: case ST: case JZ:
        snprintf(text, sizeof text, "%s r%u %u", i.op == LDI ? "LDI" : i.op == LD ? "LD" : i.op == ST ? "ST" : "JZ", i.x, i.n);
        return text;
    }
    return "an operation that does not exist";
}
static const char *encoded(enum op op, unsigned x, unsigned y, unsigned n)
{
    static char text[10];
    snprintf(text, sizeof text, "%04x", encode((struct instruction){ op, x, y, n }));
    return text;
}

TEST(a_register_and_a_byte)
{
    CHECK_STR(decoded(0x1407), "LDI r1 7");
    CHECK_STR(decoded(0x3403), "LD r1 3");
    CHECK_STR(decoded(0x4009), "ST r0 9");
    CHECK_STR(decoded(0x5c02), "JZ r3 2");
}
TEST(two_registers)
{
    CHECK_STR(decoded(0x2100), "ADD r0 r1");
    CHECK_STR(decoded(0x2b00), "ADD r2 r3");
    CHECK_STR(decoded(0x2c00), "ADD r3 r0");
}
TEST(no_operands)
{
    CHECK_STR(decoded(0x0000), "NOP");
    CHECK_STR(decoded(0xf000), "HALT");
}
TEST(a_byte_has_no_sign)
{
    CHECK_STR(decoded(0x18ff), "LDI r2 255");
    CHECK_STR(decoded(0x5080), "JZ r0 128");
}
TEST(bits_that_are_not_used_have_to_be_zero)
{
    CHECK_STR(decoded(0x2100), "ADD r0 r1");
    CHECK_STR(decoded(0x2101), "none"); /* ADD has no byte */
    CHECK_STR(decoded(0x2180), "none");
    CHECK_STR(decoded(0x1507), "none"); /* LDI has no second register */
    CHECK_STR(decoded(0x4300), "none");
    CHECK_STR(decoded(0x0001), "none");
    CHECK_STR(decoded(0x0400), "none");
    CHECK_STR(decoded(0xf001), "none");
    CHECK_STR(decoded(0xf800), "none");
}
TEST(nine_operations_do_not_exist)
{
    CHECK_STR(decoded(0x5000), "JZ r0 0");
    CHECK_STR(decoded(0xf000), "HALT");
    for (unsigned high = 6; high < 15; high++) {
        CHECK_STR(decoded((uint16_t)(high << 12)), "none");
        CHECK_STR(decoded((uint16_t)(high << 12 | 0x407)), "none");
    }
}
TEST(an_instruction_becomes_its_word)
{
    CHECK_STR(encoded(LDI, 1, 0, 7), "1407");
    CHECK_STR(encoded(ADD, 0, 1, 0), "2100");
    CHECK_STR(encoded(ADD, 2, 3, 0), "2b00");
    CHECK_STR(encoded(LD, 1, 0, 3), "3403");
    CHECK_STR(encoded(ST, 3, 0, 255), "4cff");
    CHECK_STR(encoded(JZ, 2, 0, 16), "5810");
    CHECK_STR(encoded(NOP, 0, 0, 0), "0000");
    CHECK_STR(encoded(HALT, 0, 0, 0), "f000");
}
TEST(exactly_4114_words_are_instructions)
{
    int count = 0;
    struct instruction i;
    for (uint32_t word = 0; word < 65536; word++) count += decode((uint16_t)word, &i);
    CHECK_EQ(count, 4114);
}
TEST(every_one_of_them_comes_back)
{
    int count = 0;
    for (uint32_t word = 0; word < 65536; word++) {
        struct instruction i = { 0 };
        if (!decode((uint16_t)word, &i)) continue;
        CHECK_EQ(encode(i), word);
        count++;
    }
    CHECK(count > 0);
}
