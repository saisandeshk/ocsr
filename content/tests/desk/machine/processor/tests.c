#include "check.h"

bool run(const uint8_t *code, size_t size, int64_t a, int64_t b, int64_t *result);

/* What a function made of these bytes returns for a and b. */
#define RUNS(a, b, ...) runs((const uint8_t[]){ __VA_ARGS__ }, sizeof (const uint8_t[]){ __VA_ARGS__ }, a, b)
static int64_t runs(const uint8_t *code, size_t size, int64_t a, int64_t b)
{
    int64_t result = 0;
    bool came_to_its_ret = run(code, size, a, b, &result);
    CHECK(came_to_its_ret);
    return result;
}
/* The bytes of one instruction, with a ret behind them so that it can go on if it wants to. */
#define REFUSES(...) refuses((const uint8_t[]){ __VA_ARGS__, 0xc3 }, sizeof (const uint8_t[]){ __VA_ARGS__, 0xc3 })
static bool refuses(const uint8_t *code, size_t size)
{
    int64_t result, place = 5;
    return !run(code, size, (intptr_t)&place, 1, &result);
}

TEST(a_number_in_eax_is_what_the_function_returns)
{
    CHECK_EQ(RUNS(0, 0, 0xb8, 0x2a, 0, 0, 0, 0xc3), 42);
}
TEST(mov_copies_the_middle_register_into_the_last_one)
{
    CHECK_EQ(RUNS(3, 8, 0x48, 0x89, 0xf8, 0xc3), 3); /* mov %rdi,%rax */
    CHECK_EQ(RUNS(3, 8, 0x48, 0x89, 0xf0, 0xc3), 8); /* mov %rsi,%rax */
    /* mov %rdi,%rbx; mov %rsi,%rcx; mov %rcx,%rdi; mov %rbx,%rax: rbx has kept the first argument */
    CHECK_EQ(RUNS(3, 8, 0x48, 0x89, 0xfb, 0x48, 0x89, 0xf1, 0x48, 0x89, 0xcf, 0x48, 0x89, 0xd8, 0xc3), 3);
}
TEST(add_and_sub_change_the_last_register)
{
    CHECK_EQ(RUNS(100, 1, 0x48, 0x89, 0xf8, 0x48, 0x01, 0xf0, 0xc3), 101); /* add %rsi,%rax */
    CHECK_EQ(RUNS(100, 1, 0x48, 0x89, 0xf8, 0x48, 0x29, 0xf0, 0xc3), 99);  /* sub %rsi,%rax */
    CHECK_EQ(RUNS(100, 1, 0x48, 0x89, 0xf0, 0x48, 0x29, 0xf8, 0xc3), -99); /* sub %rdi,%rax */
}
TEST(imul_has_its_registers_the_other_way_round)
{
    CHECK_EQ(RUNS(6, 7, 0x48, 0x89, 0xf8, 0x48, 0x0f, 0xaf, 0xc6, 0xc3), 42); /* imul %rsi,%rax */
    CHECK_EQ(RUNS(-6, 7, 0x48, 0x89, 0xf8, 0x48, 0x0f, 0xaf, 0xc6, 0xc3), -42);
}
TEST(a_number_can_stand_in_the_instruction)
{
    CHECK_EQ(RUNS(10, 0, 0x48, 0x89, 0xf8, 0x48, 0x83, 0xc0, 0x05, 0xc3), 15); /* add $5,%rax */
    CHECK_EQ(RUNS(10, 0, 0x48, 0x89, 0xf8, 0x48, 0x83, 0xe8, 0x7f, 0xc3), -117); /* sub $127,%rax */
}
TEST(a_number_of_one_byte_has_a_sign)
{
    CHECK_EQ(RUNS(10, 0, 0x48, 0x89, 0xf8, 0x48, 0x83, 0xc0, 0xff, 0xc3), 9);   /* add $-1,%rax */
    CHECK_EQ(RUNS(10, 0, 0x48, 0x89, 0xf8, 0x48, 0x83, 0xe8, 0x80, 0xc3), 138); /* sub $-128,%rax */
}
TEST(jmp_counts_from_the_instruction_behind_it)
{
    /* mov $1,%eax; jmp over the next mov; mov $2,%eax; ret */
    CHECK_EQ(RUNS(0, 0, 0xb8, 1, 0, 0, 0, 0xeb, 0x05, 0xb8, 2, 0, 0, 0, 0xc3), 1);
    /* and with 0 it goes on with what comes next */
    CHECK_EQ(RUNS(0, 0, 0xb8, 1, 0, 0, 0, 0xeb, 0x00, 0xb8, 2, 0, 0, 0, 0xc3), 2);
}
TEST(cmp_only_looks)
{
    /* mov %rdi,%rax; cmp %rsi,%rax; cmp $5,%rax; ret */
    CHECK_EQ(RUNS(3, 8, 0x48, 0x89, 0xf8, 0x48, 0x39, 0xf0, 0x48, 0x83, 0xf8, 0x05, 0xc3), 3);
}

/* 1 when this jump is taken after cmp %rsi,%rdi, and 0 when it is not. */
static int64_t taken(uint8_t jump, int64_t a, int64_t b)
{
    return RUNS(a, b, 0x48, 0x39, 0xf7, jump, 0x06, 0xb8, 0, 0, 0, 0, 0xc3, 0xb8, 1, 0, 0, 0, 0xc3);
}
TEST(je_and_jne_ask_whether_two_numbers_are_the_same)
{
    int64_t je_5_and_5 = taken(0x74, 5, 5), je_3_and_5 = taken(0x74, 3, 5);
    CHECK_EQ(je_5_and_5, 1);
    CHECK_EQ(je_3_and_5, 0);
    int64_t jne_5_and_5 = taken(0x75, 5, 5), jne_3_and_5 = taken(0x75, 3, 5);
    CHECK_EQ(jne_5_and_5, 0);
    CHECK_EQ(jne_3_and_5, 1);
}
TEST(jl_and_jge_ask_whether_the_first_is_less)
{
    int64_t jl_3_and_5 = taken(0x7c, 3, 5), jl_5_and_5 = taken(0x7c, 5, 5), jl_1_and_minus_1 = taken(0x7c, 1, -1);
    CHECK_EQ(jl_3_and_5, 1);
    CHECK_EQ(jl_5_and_5, 0);
    CHECK_EQ(jl_1_and_minus_1, 0);
    int64_t jge_3_and_5 = taken(0x7d, 3, 5), jge_5_and_5 = taken(0x7d, 5, 5), jge_1_and_minus_1 = taken(0x7d, 1, -1);
    CHECK_EQ(jge_3_and_5, 0);
    CHECK_EQ(jge_5_and_5, 1);
    CHECK_EQ(jge_1_and_minus_1, 1);
}
TEST(jle_and_jg_ask_whether_the_first_is_greater)
{
    int64_t jle_3_and_5 = taken(0x7e, 3, 5), jle_5_and_5 = taken(0x7e, 5, 5), jle_5_and_3 = taken(0x7e, 5, 3);
    CHECK_EQ(jle_3_and_5, 1);
    CHECK_EQ(jle_5_and_5, 1);
    CHECK_EQ(jle_5_and_3, 0);
    int64_t jg_3_and_5 = taken(0x7f, 3, 5), jg_5_and_5 = taken(0x7f, 5, 5), jg_5_and_3 = taken(0x7f, 5, 3);
    CHECK_EQ(jg_3_and_5, 0);
    CHECK_EQ(jg_5_and_5, 0);
    CHECK_EQ(jg_5_and_3, 1);
}
TEST(numbers_so_far_apart_that_the_difference_does_not_fit)
{
    int64_t jl_smallest_and_1 = taken(0x7c, INT64_MIN, 1), jg_largest_and_minus_1 = taken(0x7f, INT64_MAX, -1);
    CHECK_EQ(jl_smallest_and_1, 1);
    CHECK_EQ(jg_largest_and_minus_1, 1);
    int64_t jge_smallest_and_1 = taken(0x7d, INT64_MIN, 1), jle_largest_and_minus_1 = taken(0x7e, INT64_MAX, -1);
    CHECK_EQ(jge_smallest_and_1, 0);
    CHECK_EQ(jle_largest_and_minus_1, 0);
}
TEST(test_compares_a_register_with_zero)
{
    /* test %rdi,%rdi; jg over the next two; mov $0,%eax; ret; mov $1,%eax; ret */
    for (int64_t a = -1; a <= 1; a++)
        CHECK_EQ(RUNS(a, 9, 0x48, 0x85, 0xff, 0x7f, 0x06, 0xb8, 0, 0, 0, 0, 0xc3, 0xb8, 1, 0, 0, 0, 0xc3), a > 0);
}
TEST_WITHIN(a_jump_can_go_back, 1)
{
    /* long sum(long n) { long s = 0; for (long i = 1; i <= n; i++) s += i; return s; } */
    CHECK_EQ(RUNS(100, 0, 0xb8, 0x01, 0x00, 0x00, 0x00, 0xba, 0x00, 0x00, 0x00, 0x00, 0xeb, 0x0b, 0x0f, 0x1f, 0x40, 0x00,
                  0x48, 0x01, 0xc2, 0x48, 0x83, 0xc0, 0x01, 0x48, 0x39, 0xf8, 0x7e, 0xf4, 0x48, 0x89, 0xd0, 0xc3), 5050);
}
TEST_WITHIN(sub_sets_the_flags_as_well, 1)
{
    /* long power(long x, long n) as -O1 makes it, without the gap before the loop: imul, sub $1,%rsi and jne */
    static const uint8_t power[] = { 0x48, 0x85, 0xf6, 0x7e, 0x10, 0xb8, 0x01, 0x00, 0x00, 0x00, 0x48, 0x0f, 0xaf, 0xc7,
                                     0x48, 0x83, 0xee, 0x01, 0x75, 0xf6, 0xc3, 0xb8, 0x01, 0x00, 0x00, 0x00, 0xc3 };
    CHECK_EQ(runs(power, sizeof power, 3, 13), 1594323);
    CHECK_EQ(runs(power, sizeof power, 3, 0), 1);
}
TEST_WITHIN(the_greatest_common_divisor, 1)
{
    /* long gcd(long a, long b) { while (a != b) { if (a > b) a -= b; else b -= a; } return a; } */
    static const uint8_t gcd[] = { 0x48, 0x89, 0xf8, 0xeb, 0x0e, 0x66, 0x66, 0x2e, 0x0f, 0x1f, 0x84, 0x00, 0x00, 0x00, 0x00, 0x00,
                                   0x48, 0x29, 0xc6, 0x48, 0x39, 0xf0, 0x74, 0x07, 0x7e, 0xf6, 0x48, 0x29, 0xf0, 0xeb, 0xf4, 0xc3 };
    CHECK_EQ(runs(gcd, sizeof gcd, 462, 1071), 21);
    CHECK_EQ(runs(gcd, sizeof gcd, 17, 17), 17);
}
TEST_WITHIN(a_square_root_in_whole_numbers, 1)
{
    /* long root(long n) { long r = 0; while (r * r <= n) r++; return r - 1; } */
    static const uint8_t root[] = { 0xb8, 0x00, 0x00, 0x00, 0x00, 0xeb, 0x0d, 0x66, 0x0f, 0x1f, 0x84, 0x00, 0x00, 0x00, 0x00, 0x00,
                                    0x48, 0x83, 0xc0, 0x01, 0x48, 0x89, 0xc2, 0x48, 0x0f, 0xaf, 0xd0, 0x48, 0x39, 0xfa, 0x7e, 0xf0,
                                    0x48, 0x83, 0xe8, 0x01, 0xc3 };
    CHECK_EQ(runs(root, sizeof root, 1000000, 0), 1000);
    CHECK_EQ(runs(root, sizeof root, 99, 0), 9);
}
TEST(what_it_does_not_know_it_does_not_do)
{
    CHECK(REFUSES(0x0f, 0x05));             /* syscall */
    CHECK(REFUSES(0x48, 0x31, 0xc0));       /* xor %rax,%rax */
    CHECK(REFUSES(0x48, 0x83, 0xe0, 0x01)); /* and $1,%rax: 83 with a 4 in the middle */
    CHECK(REFUSES(0x73, 0x00));             /* jae: a jump that is not in the table */
}
TEST(a_place_in_memory_is_no_register)
{
    CHECK(REFUSES(0x48, 0x89, 0x37)); /* mov %rsi,(%rdi): the first two bits are 00 */
    CHECK(REFUSES(0x48, 0x01, 0x37)); /* add %rsi,(%rdi) */
}
