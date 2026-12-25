#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>

enum { NOP, LDI, HALT = 15 };

/* The fields of a word that these need. */
static unsigned op(uint16_t word)
{
    return word >> 12;
}
static unsigned x(uint16_t word)
{
    return word >> 10 & 3;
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
    uint16_t value; /* from E on: what it will write */
};

struct pipeline {
    uint16_t reg[4];
    unsigned pc;      /* of the next fetch */
    struct slot e, r; /* the two latches: what is in E and in R now */
};

static bool halts(struct slot s)
{
    return s.valid && op(s.word) == HALT;
}

/* What is fetched in this cycle. */
static struct slot fetch(const struct pipeline *now, const uint16_t *program)
{
    if (halts(now->e) || halts(now->r))
        return (struct slot){ 0 };
    return (struct slot){ .valid = true, .pc = now->pc, .word = program[now->pc] };
}

/* The state after this cycle. All of it is computed from the state before. */
static struct pipeline tick(const struct pipeline *now, struct slot fetched)
{
    struct pipeline next = *now;
    if (now->r.valid && op(now->r.word) == LDI)
        next.reg[x(now->r.word)] = now->r.value;
    next.r = now->e;
    if (now->e.valid && op(now->e.word) == LDI)
        next.r.value = (uint16_t)n(now->e.word);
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
        if (now.r.valid && op(now.r.word) == LDI)
            printf(" r%u=%04x", x(now.r.word), now.r.value);
        putchar('\n');

        retired += now.r.valid;
        over = halts(now.r);
        now = tick(&now, fetched);
    }
    printf("halt: %u instructions, %u cycles\n", retired, cycle);
    printf("r0=%04x r1=%04x r2=%04x r3=%04x\n", now.reg[0], now.reg[1], now.reg[2], now.reg[3]);
    return 0;
}
