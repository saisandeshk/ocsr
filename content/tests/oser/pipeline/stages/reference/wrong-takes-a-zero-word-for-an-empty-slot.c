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

/* What F hands to E. */
struct fetched {
    bool valid;
    unsigned pc;
    uint16_t word;
};

/* What E hands to R: all that is left to do. */
struct executed {
    bool valid;
    unsigned pc;
    struct instruction i;
    uint16_t value; /* for a register */
};

/* Everything that a clock edge changes. */
struct cpu {
    bool fetching;
    unsigned pc;       /* in F */
    struct fetched e;  /* in E */
    struct executed r; /* in R */
    uint16_t reg[4];
};

/* ---- One cycle ---- */

static struct executed execute(const struct fetched *e)
{
    struct executed to = { .valid = e->word != 0, .pc = e->pc };
    decode(e->word, &to.i);
    if (to.i.op == LDI)
        to.value = (uint16_t)to.i.n;
    return to;
}

/* The state after the next edge. All stages work at the same time, so they only look at the state before it. */
static struct cpu tick(const struct cpu *now, const uint16_t *program)
{
    struct cpu next = *now;
    if (now->r.valid && now->r.i.op == LDI)
        next.reg[now->r.i.x] = now->r.value;

    next.r = now->e.valid ? execute(&now->e) : (struct executed){ .valid = false };
    next.e = (struct fetched){ .valid = false };
    if (next.r.valid && next.r.i.op == HALT) {
        next.fetching = false;
    } else if (now->fetching) {
        next.e = (struct fetched){ true, now->pc, program[now->pc] };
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

static void show(unsigned cycle, const struct cpu *now)
{
    printf("%u", cycle);
    show_stage(now->fetching, now->pc);
    show_stage(now->e.valid, now->e.pc);
    show_stage(now->r.valid, now->r.pc);
    if (now->r.valid && now->r.i.op == LDI)
        printf(" r%u=%04x", now->r.i.x, now->r.value);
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
    bool halted = false;
    for (unsigned cycle = 1; !halted; cycle++) {
        show(cycle, &cpu);
        retired += cpu.r.valid;
        halted = cpu.r.valid && cpu.r.i.op == HALT;
        cpu = tick(&cpu, program);
    }

    printf("halt after %u\n", retired);
    printf("r0=%04x r1=%04x r2=%04x r3=%04x\n", cpu.reg[0], cpu.reg[1], cpu.reg[2], cpu.reg[3]);
    return 0;
}
