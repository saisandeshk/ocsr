#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

enum { WORDS = 256 };

/* From decode.c of the CPU. */
enum op { NOP, LDI, ADD, LD, ST, JZ, HALT };
struct instruction {
    enum op op;
    unsigned x, y, n;
};
bool decode(uint16_t word, struct instruction *to);

/* What F hands to E. Behind the program there is no word, which only matters once E gets there. */
struct fetched {
    bool valid, exists;
    unsigned pc;
    uint16_t word;
};

/* What E hands to R: all that is left to do. */
struct executed {
    bool valid, fault;
    unsigned pc;
    struct instruction i;
    uint16_t value; /* for a register or a data word */
    bool jumps;
};

/* Everything that a clock edge changes. */
struct cpu {
    bool fetching;
    unsigned pc;       /* in F */
    struct fetched e;  /* in E */
    struct executed r; /* in R */
    uint16_t reg[4], data[WORDS];
};

/* ---- One cycle ---- */

static bool reads(const struct instruction *i, unsigned reg)
{
    switch (i->op) {
    case ADD:
        return i->x == reg || i->y == reg;
    case ST:
    case JZ:
        return i->x == reg;
    default:
        return false;
    }
}

/* The value of a register as E sees it: a result in R has not been written yet. */
static uint16_t operand(const struct cpu *now, unsigned reg)
{
    const struct executed *r = &now->r;
    bool has_result = r->valid && !r->fault && (r->i.op == LDI || r->i.op == ADD);
    return has_result && r->i.x == reg ? r->value : now->reg[reg];
}

static struct executed execute(const struct cpu *now)
{
    struct executed to = { .valid = true, .pc = now->e.pc };
    if (!now->e.exists || !decode(now->e.word, &to.i)) {
        to.fault = true;
        return to;
    }
    switch (to.i.op) {
    case LDI:
        to.value = (uint16_t)to.i.n;
        break;
    case ADD:
        to.value = (uint16_t)(operand(now, to.i.x) + operand(now, to.i.y));
        break;
    case ST:
        to.value = operand(now, to.i.x);
        break;
    case JZ:
        to.jumps = operand(now, to.i.x) == 0;
        break;
    default:
        break;
    }
    return to;
}

/* Data that is still being loaded cannot be passed on. */
static bool must_wait(const struct cpu *now, const struct executed *e)
{
    return !e->fault && now->r.valid && !now->r.fault && now->r.i.op == LD && reads(&e->i, now->r.i.x);
}

static void retire(const struct executed *r, struct cpu *next)
{
    if (!r->valid || r->fault)
        return;
    if (r->i.op == LDI || r->i.op == ADD)
        next->reg[r->i.x] = r->value;
    else if (r->i.op == LD)
        next->reg[r->i.x] = next->data[r->i.n];
    else if (r->i.op == ST)
        next->data[r->i.n] = r->value;
}

/* The state after the next edge. All stages work at the same time, so they only look at the state before it. */
static struct cpu tick(const struct cpu *now, const uint16_t *program, size_t count)
{
    struct cpu next = *now;
    retire(&now->r, &next);

    next.r = (struct executed){ .valid = false };
    if (now->e.valid) {
        struct executed done = execute(now);
        if (must_wait(now, &done))
            return next; /* E and F keep what they have, and nothing follows into R */
        next.r = done;
    }

    next.e = (struct fetched){ .valid = false };
    if (next.r.valid && (next.r.fault || next.r.i.op == HALT)) {
        next.fetching = false;
    } else if (next.r.jumps) {
        next.pc = next.r.i.n;
    } else if (now->fetching) {
        bool exists = now->pc < count;
        next.e = (struct fetched){ true, exists, now->pc, exists ? program[now->pc] : 0 };
        next.pc++;
    }
    return next;
}

/* ---- What is shown ---- */

static void show_stage(bool valid, unsigned pc)
{
    if (valid)
        printf(" %u", pc);
    else
        printf(" -");
}

static void show_effect(const struct cpu *now)
{
    const struct executed *r = &now->r;
    if (!r->valid || r->fault)
        return;
    if (r->i.op == LDI || r->i.op == ADD)
        printf(" r%u=%04x", r->i.x, r->value);
    else if (r->i.op == LD)
        printf(" r%u=%04x", r->i.x, now->data[r->i.n]);
    else if (r->i.op == ST)
        printf(" [%u]=%04x", r->i.n, r->value);
    else if (r->jumps)
        printf(" jump %u", r->i.n);
}

static void show(unsigned cycle, const struct cpu *now)
{
    printf("%u", cycle);
    show_stage(now->fetching, now->pc);
    show_stage(now->e.valid, now->e.pc);
    show_stage(now->r.valid, now->r.pc);
    show_effect(now);
    putchar('\n');
}

int main(void)
{
    uint16_t program[WORDS];
    size_t count = 0;
    unsigned word;
    while (count < WORDS && scanf("%4x", &word) == 1)
        program[count++] = (uint16_t)word;

    struct cpu cpu = { .fetching = true };
    unsigned retired = 0;
    const char *reason = NULL;
    for (unsigned cycle = 1; !reason; cycle++) {
        show(cycle, &cpu);
        struct instruction i;
        if (cpu.fetching && (cpu.pc >= count || !decode(program[cpu.pc], &i))) {
            reason = "fault";
        } else if (cpu.r.valid) {
            retired++;
            if (cpu.r.i.op == HALT)
                reason = "halt";
        }
        cpu = tick(&cpu, program, count);
    }

    printf("%s after %u\n", reason, retired);
    printf("r0=%04x r1=%04x r2=%04x r3=%04x\n", cpu.reg[0], cpu.reg[1], cpu.reg[2], cpu.reg[3]);
    for (int i = 0; i < WORDS; i++)
        if (cpu.data[i] != 0)
            printf("[%d]=%04x\n", i, cpu.data[i]);
    return 0;
}
