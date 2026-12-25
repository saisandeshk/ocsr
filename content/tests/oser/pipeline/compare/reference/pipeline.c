#include "pipeline.h"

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

/* All stages work at the same time, so they only look at the state before the edge. */
struct cpu tick(const struct cpu *now, const uint16_t *program, size_t count)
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

static void show_stage(FILE *to, bool valid, unsigned pc)
{
    if (valid)
        fprintf(to, " %u", pc);
    else
        fprintf(to, " -");
}

void show(FILE *to, unsigned long cycle, const struct cpu *now)
{
    fprintf(to, "%lu", cycle);
    show_stage(to, now->fetching, now->pc);
    show_stage(to, now->e.valid, now->e.pc);
    show_stage(to, now->r.valid, now->r.pc);
    fputc('\n', to);
}
