#include "check.h"
#include "heap.h"

struct machine { uint16_t r[4]; unsigned pc; uint16_t data[256]; };
enum status { PROGRESS, HALTED, FAULT };
enum effect { NO_EFFECT, REGISTER, MEMORY, BRANCH };
struct trace { enum effect effect; unsigned where; uint16_t value; };
enum status step(struct machine *m, const uint16_t *program, size_t count, struct trace *t);

static struct machine m;
static const uint16_t *program;
static size_t count;
/* A program ends where memory ends, so that a fetch behind it is noticed. */
#define PROGRAM(...) load((uint16_t[]){ __VA_ARGS__ }, sizeof (uint16_t[]){ __VA_ARGS__ })
static void load(const uint16_t *words, size_t bytes)
{
    program = at_the_edge(words, bytes);
    count = bytes / 2;
    m = (struct machine){ 0 };
}
/* Runs one instruction and says what it did: "r1=7", "[3]=7", "next 2", "next 5, taken", "nothing", "halted" or "fault". */
static const char *did(void)
{
    static char text[60];
    struct trace t = { BRANCH, 1000, 1000 };
    enum status s = step(&m, program, count, &t);
    if (s == FAULT) return "fault";
    if (s == HALTED) return t.effect == NO_EFFECT ? "halted" : "halted with an effect";
    CHECK_EQ(s, PROGRESS);
    switch (t.effect) {
    case NO_EFFECT: return "nothing";
    case REGISTER: snprintf(text, sizeof text, "r%u=%u", t.where, t.value); break;
    case MEMORY: snprintf(text, sizeof text, "[%u]=%u", t.where, t.value); break;
    case BRANCH: snprintf(text, sizeof text, "next %u%s", t.where, t.value == 1 ? ", taken" : t.value ? ", with a strange value" : ""); break;
    }
    return text;
}
/* "0 7 0 0 pc 3" */
static const char *now(void)
{
    static char text[60];
    snprintf(text, sizeof text, "%u %u %u %u pc %u", m.r[0], m.r[1], m.r[2], m.r[3], m.pc);
    return text;
}

TEST(a_number_is_loaded)
{
    PROGRAM(0x1407);
    CHECK_STR(did(), "r1=7");
    CHECK_STR(now(), "0 7 0 0 pc 1");
}
TEST(two_registers_are_added)
{
    PROGRAM(0x2100, 0x2f00);
    m = (struct machine){ .r = { 3, 4, 0, 40000 } };
    CHECK_STR(did(), "r0=7");
    CHECK_STR(did(), "r3=14464"); /* twice itself, and it wraps around */
    CHECK_STR(now(), "7 4 0 14464 pc 2");
}
TEST(a_word_goes_to_memory_and_back)
{
    PROGRAM(0x1007, 0x4003, 0x3403, 0xf000);
    CHECK_STR(did(), "r0=7");
    CHECK_STR(did(), "[3]=7");
    CHECK_EQ(m.data[3], 7);
    CHECK_STR(did(), "r1=7");
    CHECK_STR(did(), "halted");
    CHECK_STR(now(), "7 7 0 0 pc 3"); /* HALT stays where it is */
}
TEST(nop_only_goes_on)
{
    PROGRAM(0x0000, 0x0000);
    CHECK_STR(did(), "nothing");
    CHECK_STR(did(), "nothing");
    CHECK_STR(now(), "0 0 0 0 pc 2");
}
TEST(a_branch_on_zero_is_taken)
{
    PROGRAM(0x5002, 0x1001, 0xf000);
    CHECK_STR(did(), "next 2, taken");
    CHECK_STR(did(), "halted");
    CHECK_STR(now(), "0 0 0 0 pc 2");
}
TEST(any_other_value_goes_on)
{
    PROGRAM(0x5402, 0x5803, 0x0000);
    m.r[1] = 1;
    m.r[2] = 0x0100; /* only its low byte is zero */
    CHECK_STR(did(), "next 1");
    CHECK_STR(did(), "next 2");
    CHECK_STR(now(), "0 1 256 0 pc 2");
}
TEST(a_branch_can_go_back_or_stay)
{
    PROGRAM(0x0000, 0x5000, 0x5402);
    did();
    CHECK_STR(did(), "next 0, taken");
    CHECK_STR(now(), "0 0 0 0 pc 0");
    m.pc = 2;
    CHECK_STR(did(), "next 2, taken");
    CHECK_STR(now(), "0 0 0 0 pc 2");
}
TEST(the_target_is_an_instruction_not_a_data_word)
{
    PROGRAM(0x5002, 0x0000, 0xf000);
    m.data[2] = 1;
    CHECK_STR(did(), "next 2, taken");
}
TEST(all_data_words_can_be_used)
{
    PROGRAM(0x1c2a, 0x4cff, 0x32ff, 0x30ff);
    did();
    CHECK_STR(did(), "[255]=42");
    CHECK_STR(did(), "fault"); /* 32ff has a bit too many */
    m.pc = 3;
    CHECK_STR(did(), "r0=42");
}
TEST(behind_the_program_it_faults)
{
    PROGRAM(0x0000);
    did();
    CHECK_STR(did(), "fault");
    CHECK_STR(now(), "0 0 0 0 pc 1");
}
TEST(a_branch_out_of_the_program_faults_at_the_next_fetch)
{
    PROGRAM(0x50c8);
    CHECK_STR(did(), "next 200, taken");
    CHECK_STR(now(), "0 0 0 0 pc 200");
    CHECK_STR(did(), "fault");
    CHECK_STR(now(), "0 0 0 0 pc 200");
}
TEST(a_program_can_have_256_words)
{
    static uint16_t nops[256];
    load(nops, sizeof nops);
    for (int i = 0; i < 256; i++) CHECK_STR(did(), "nothing");
    CHECK_EQ(m.pc, 256);
    CHECK_STR(did(), "fault");
    CHECK_EQ(m.pc, 256);
}
TEST(a_fault_changes_nothing)
{
    static const uint16_t bad[] = { 0x2101, 0x1507, 0x4103, 0x5102, 0x6000, 0xf001 };
    for (int i = 0; i < 6; i++) {
        PROGRAM(0x0000, bad[i], 0x0000);
        for (int k = 0; k < 256; k++) m.data[k] = (uint16_t)(k * 3);
        m.r[0] = 9, m.r[2] = 8;
        CHECK_STR(did(), "nothing");
        struct machine before = m;
        CHECK_STR(did(), "fault");
        CHECK_STR(now(), "9 0 8 0 pc 1");
        CHECK_MEM(m.data, before.data, sizeof m.data);
    }
}
