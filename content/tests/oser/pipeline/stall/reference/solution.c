#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>

enum { NOP, LDI, ADD, LD, ST, HALT = 15 };

/* The fields of a word. */
static unsigned op(uint16_t word)
{
    return word >> 12;
}
static unsigned x(uint16_t word)
{
    return word >> 10 & 3;
}
static unsigned y(uint16_t word)
{
    return word >> 8 & 3;
}
static unsigned n(uint16_t word)
{
    return word & 0xff;
}

/* An instruction on its way, or an empty slot. */
struct slot {
    bool valid;
    unsigned pc;
    uint16_t word;
    uint16_t value; /* from E on: the result, or the word to store */
};

struct pipeline {
    uint16_t reg[4], data[256];
    unsigned pc;      /* of the next fetch */
    struct slot e, r; /* the two latches: what is in E and in R now */
};

static bool halts(struct slot s)
{
    return s.valid && op(s.word) == HALT;
}

static bool reads(uint16_t word, unsigned reg)
{
    if (op(word) == ADD)
        return x(word) == reg || y(word) == reg;
    return op(word) == ST && x(word) == reg;
}

/* Whether E has to wait: R is loading what it reads, and the word is there only at the end of the cycle. */
static bool waits(const struct pipeline *now)
{
    return now->e.valid && now->r.valid && op(now->r.word) == LD && reads(now->e.word, x(now->r.word));
}

/* What is fetched in this cycle. */
static struct slot fetch(const struct pipeline *now, const uint16_t *program)
{
    if (halts(now->e) || halts(now->r))
        return (struct slot){ 0 };
    return (struct slot){ .valid = true, .pc = now->pc, .word = program[now->pc] };
}

/* The value of a register for the instruction in E. The one in R may be about to write it. */
static uint16_t operand(const struct pipeline *now, unsigned reg)
{
    struct slot r = now->r;
    bool pending = r.valid && (op(r.word) == LDI || op(r.word) == ADD) && x(r.word) == reg;
    return pending ? r.value : now->reg[reg];
}

/* The state after this cycle. All of it is computed from the state before. */
static struct pipeline tick(const struct pipeline *now, struct slot fetched)
{
    struct pipeline next = *now;
    struct slot e = now->e, r = now->r;
    if (r.valid) {
        if (op(r.word) == LDI || op(r.word) == ADD)
            next.reg[x(r.word)] = r.value;
        else if (op(r.word) == LD)
            next.reg[x(r.word)] = now->data[n(r.word)];
        else if (op(r.word) == ST)
            next.data[n(r.word)] = r.value;
    }
    if (waits(now)) {
        next.r = (struct slot){ 0 }; /* E keeps its instruction, and the same word is fetched again */
        return next;
    }
    if (e.valid) {
        if (op(e.word) == LDI)
            e.value = (uint16_t)n(e.word);
        else if (op(e.word) == ADD)
            e.value = (uint16_t)(operand(now, x(e.word)) + operand(now, y(e.word)));
        else if (op(e.word) == ST)
            e.value = operand(now, x(e.word));
    }
    next.r = e;
    next.e = fetched;
    next.pc = now->pc + 1;
    return next;
}

static void show(char stage, struct slot s)
{
    if (s.valid)
        printf(" %c%u", stage, s.pc);
    else
        printf(" %c-", stage);
}

/* What the instruction in R does. */
static void show_effect(const struct pipeline *now)
{
    struct slot r = now->r;
    if (r.valid && (op(r.word) == LDI || op(r.word) == ADD))
        printf(" r%u=%04x", x(r.word), r.value);
    else if (r.valid && op(r.word) == LD)
        printf(" r%u=%04x", x(r.word), now->data[n(r.word)]);
    else if (r.valid && op(r.word) == ST)
        printf(" [%u]=%04x", n(r.word), r.value);
}

/* Reads the hexadecimal words of the program, and returns how many there are. */
static unsigned read_program(uint16_t program[256])
{
    unsigned count = 0;
    for (unsigned word; count < 256 && scanf("%4x", &word) == 1;)
        program[count++] = (uint16_t)word;
    return count;
}

int main(void)
{
    uint16_t program[256];
    if (read_program(program) == 0)
        return 1;
    struct pipeline now = { 0 };
    unsigned retired = 0, cycle = 0;
    for (bool over = false; !over;) {
        struct slot fetched = fetch(&now, program);
        printf("%u", ++cycle);
        show('F', fetched);
        show('E', now.e);
        show('R', now.r);
        show_effect(&now);
        putchar('\n');

        retired += now.r.valid;
        over = halts(now.r);
        now = tick(&now, fetched);
    }
    printf("halt: %u instructions, %u cycles\n", retired, cycle);
    printf("r0=%04x r1=%04x r2=%04x r3=%04x\n", now.reg[0], now.reg[1], now.reg[2], now.reg[3]);
    for (int i = 0; i < 256; i++)
        if (now.data[i])
            printf("[%d]=%04x\n", i, now.data[i]);
    return 0;
}
