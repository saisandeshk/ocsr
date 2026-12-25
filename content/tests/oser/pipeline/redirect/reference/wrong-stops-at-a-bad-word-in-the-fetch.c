#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>

enum { NOP, LDI, ADD, LD, ST, JZ, HALT = 15 };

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

/* Whether the word is an instruction. The fields that it does not use have to be zero. */
static bool legal(uint16_t word)
{
    switch (op(word)) {
    case NOP:
    case HALT:
        return (word & 0xfff) == 0;
    case ADD:
        return n(word) == 0;
    case LDI:
    case LD:
    case ST:
    case JZ:
        return y(word) == 0;
    default:
        return false;
    }
}

/* An instruction on its way, or an empty slot. */
struct slot {
    bool valid;
    bool fault; /* no instruction. That matters only when it reaches R. */
    unsigned pc;
    uint16_t word;
    uint16_t value; /* from E on: the result, the word to store, or whether it jumps */
};

struct pipeline {
    uint16_t reg[4], data[256];
    unsigned pc;      /* of the next fetch */
    struct slot e, r; /* the two latches: what is in E and in R now */
};

/* Whether nothing comes after it. */
static bool ends(struct slot s)
{
    return s.valid && (s.fault || op(s.word) == HALT);
}

static bool reads(uint16_t word, unsigned reg)
{
    if (op(word) == ADD)
        return x(word) == reg || y(word) == reg;
    return (op(word) == ST || op(word) == JZ) && x(word) == reg;
}

/* Whether E has to wait: R is loading what it reads, and the word is there only at the end of the cycle. */
static bool waits(const struct pipeline *now)
{
    return now->e.valid && !now->e.fault && now->r.valid && op(now->r.word) == LD && reads(now->e.word, x(now->r.word));
}

/* What is fetched in this cycle. */
static struct slot fetch(const struct pipeline *now, const uint16_t *program, unsigned count)
{
    if (ends(now->e) || ends(now->r))
        return (struct slot){ 0 };
    if (now->pc >= count || !legal(program[now->pc]))
        return (struct slot){ .valid = true, .fault = true, .pc = now->pc };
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
    if (r.valid && !r.fault) {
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
    next.e = fetched;
    next.pc = now->pc + 1;
    if (e.valid && !e.fault) {
        if (op(e.word) == LDI) {
            e.value = (uint16_t)n(e.word);
        } else if (op(e.word) == ADD) {
            e.value = (uint16_t)(operand(now, x(e.word)) + operand(now, y(e.word)));
        } else if (op(e.word) == ST) {
            e.value = operand(now, x(e.word));
        } else if (op(e.word) == JZ) {
            e.value = operand(now, x(e.word)) == 0;
            if (e.value) { /* the fetch of this cycle came from the wrong place */
                next.e = (struct slot){ 0 };
                next.pc = n(e.word);
            }
        }
    }
    next.r = e;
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
    if (!r.valid || r.fault)
        return;
    if (op(r.word) == LDI || op(r.word) == ADD)
        printf(" r%u=%04x", x(r.word), r.value);
    else if (op(r.word) == LD)
        printf(" r%u=%04x", x(r.word), now->data[n(r.word)]);
    else if (op(r.word) == ST)
        printf(" [%u]=%04x", n(r.word), r.value);
    else if (op(r.word) == JZ && r.value)
        printf(" jump %u", n(r.word));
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
    const unsigned count = read_program(program);
    struct pipeline now = { 0 };
    unsigned retired = 0, cycle = 0;
    for (bool over = false; !over;) {
        struct slot fetched = fetch(&now, program, count);
        if (fetched.fault) {
            printf("fault: %u instructions, %u cycles\n", retired, cycle);
            break;
        }
        printf("%u", ++cycle);
        show('F', fetched);
        show('E', now.e);
        show('R', now.r);
        show_effect(&now);
        putchar('\n');

        retired += now.r.valid && !now.r.fault;
        over = ends(now.r);
        if (over)
            printf("%s: %u instructions, %u cycles\n", now.r.fault ? "fault" : "halt", retired, cycle);
        now = tick(&now, fetched);
    }
    printf("r0=%04x r1=%04x r2=%04x r3=%04x\n", now.reg[0], now.reg[1], now.reg[2], now.reg[3]);
    for (int i = 0; i < 256; i++)
        if (now.data[i])
            printf("[%d]=%04x\n", i, now.data[i]);
    return 0;
}
