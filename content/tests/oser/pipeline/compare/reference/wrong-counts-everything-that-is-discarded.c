#include "pipeline.h"

#include <stdlib.h>

/* From step.c of the CPU. */
struct machine {
    uint16_t r[4];
    unsigned pc;
    uint16_t data[WORDS];
};
enum status { PROGRESS, HALTED, FAULT };
enum effect { NO_EFFECT, REGISTER, MEMORY, BRANCH };
struct trace {
    enum effect effect;
    unsigned where;
    uint16_t value;
};
enum status step(struct machine *m, const uint16_t *program, size_t count, struct trace *t);

struct retired {
    enum status status;
    unsigned pc;
    uint16_t word;
    struct trace trace;
};

bool follow(struct machine *m, const uint16_t *program, size_t count, const struct retired *r)
{
    unsigned pc = m->pc;
    struct trace t;
    enum status status = step(m, program, count, &t);
    if (r->status != status || r->pc != pc)
        return false;
    if (status == FAULT)
        return true;
    if (r->word != program[pc] || r->trace.effect != t.effect)
        return false;
    return t.effect == NO_EFFECT || (r->trace.where == t.where && r->trace.value == t.value);
}

/* What the instruction in R does, in the words of the sequential CPU. */
static struct retired retirement(const struct cpu *now, const uint16_t *program)
{
    const struct executed *e = &now->r;
    if (e->fault)
        return (struct retired){ .status = FAULT, .pc = e->pc };
    struct retired r = { .status = PROGRESS, .pc = e->pc, .word = program[e->pc] };
    switch (e->i.op) {
    case NOP:
        break;
    case HALT:
        r.status = HALTED;
        break;
    case LDI:
    case ADD:
        r.trace = (struct trace){ REGISTER, e->i.x, e->value };
        break;
    case LD:
        r.trace = (struct trace){ REGISTER, e->i.x, now->data[e->i.n] };
        break;
    case ST:
        r.trace = (struct trace){ MEMORY, e->i.n, e->value };
        break;
    case JZ:
        r.trace = (struct trace){ BRANCH, e->jumps ? e->i.n : e->pc + 1, e->jumps };
        break;
    }
    return r;
}

struct report {
    const char *reason; /* NULL when the two CPUs did not do the same */
    unsigned long retired, cycles, stalls, discarded;
};

/* Runs both CPUs until a HALT, a fault or the limit. */
static struct report run(const uint16_t *program, size_t count, unsigned long limit)
{
    enum { WINDOW = 8 };
    static struct cpu last[WINDOW]; /* the states in the last cycles */
    static struct machine sequential;
    struct cpu cpu = { .fetching = true };
    struct report to = { .reason = NULL };

    /* No instruction costs more than three cycles, one of them for waiting and one for a jump. */
    while (to.cycles < 3 * limit + 2) {
        last[to.cycles++ % WINDOW] = cpu;
        if (cpu.r.valid) {
            struct retired r = retirement(&cpu, program);
            if (!follow(&sequential, program, count, &r))
                break;
            to.retired += r.status != FAULT;
            if (r.status == FAULT)
                to.reason = "fault";
            else if (r.status == HALTED)
                to.reason = "halt";
            else if (to.retired == limit)
                to.reason = "limit";
            if (to.reason)
                return to;
        }
        struct cpu next = tick(&cpu, program, count);
        to.stalls += cpu.e.valid && !next.r.valid;
        to.discarded += next.r.valid && !next.e.valid;
        cpu = next;
    }

    fprintf(stderr, "after %lu instructions the pipeline does not do what the sequential CPU does\n", to.retired);
    for (unsigned long c = to.cycles > WINDOW ? to.cycles - WINDOW : 0; c < to.cycles; c++)
        show(stderr, c + 1, &last[c % WINDOW]);
    return to;
}

int main(int argc, char **argv)
{
    uint16_t program[WORDS];
    size_t count = 0;
    unsigned word;
    while (count < WORDS && scanf("%4x", &word) == 1)
        program[count++] = (uint16_t)word;

    struct report r = run(program, count, argc > 1 ? strtoul(argv[1], NULL, 10) : 1000000);
    if (!r.reason)
        return 1;
    if (argc > 1)
        printf("%s\nretired %lu\ncycles %lu\nstalls %lu\ndiscarded %lu\n", r.reason, r.retired, r.cycles, r.stalls,
               r.discarded);
    else
        printf("%lu %lu\n", r.retired, r.cycles);
    return 0;
}
