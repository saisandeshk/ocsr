#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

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

/* What one instruction did. The two machines have to agree on all of it. */
struct event {
    unsigned pc;
    uint16_t word;
    enum { PROGRESS, HALTED, FAULT } status;
    enum { NOTHING, REGISTER, MEMORY, JUMP } what;
    unsigned where;
    uint16_t value;
};

/* The sequential machine: one instruction after the other. */

struct cpu {
    uint16_t reg[4], data[256];
    unsigned pc;
};

static struct event step(struct cpu *m, const uint16_t *program, unsigned count)
{
    struct event did = { .pc = m->pc };
    if (m->pc >= count || !legal(program[m->pc])) {
        did.status = FAULT;
        return did;
    }
    const uint16_t word = did.word = program[m->pc++];
    switch (op(word)) {
    case LDI:
    case ADD:
    case LD:
        did.what = REGISTER;
        did.where = x(word);
        did.value = op(word) == LDI ? (uint16_t)n(word) :
                    op(word) == LD  ? m->data[n(word)] :
                                      (uint16_t)(m->reg[x(word)] + m->reg[y(word)]);
        m->reg[x(word)] = did.value;
        break;
    case ST:
        did.what = MEMORY;
        did.where = n(word);
        did.value = m->data[n(word)] = m->reg[x(word)];
        break;
    case JZ:
        if (m->reg[x(word)] == 0) {
            did.what = JUMP;
            did.where = m->pc = n(word);
        }
        break;
    case HALT:
        did.status = HALTED;
        m->pc--;
        break;
    }
    return did;
}

/* The pipeline. */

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
    bool forwards;    /* or E misses the result in R, which is a mistake to look for */
    unsigned stalls, discarded;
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
    bool pending = now->forwards && r.valid && (op(r.word) == LDI || op(r.word) == ADD) && x(r.word) == reg;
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
        next.stalls++;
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
                next.discarded++;
            }
        }
    }
    next.r = e;
    return next;
}

/* What the instruction in R does. */
static struct event retire(const struct pipeline *now)
{
    const struct slot r = now->r;
    struct event did = { .pc = r.pc, .word = r.word };
    if (r.fault) {
        did.status = FAULT;
        return did;
    }
    switch (op(r.word)) {
    case LDI:
    case ADD:
        did = (struct event){ r.pc, r.word, PROGRESS, REGISTER, x(r.word), r.value };
        break;
    case LD:
        did = (struct event){ r.pc, r.word, PROGRESS, REGISTER, x(r.word), now->data[n(r.word)] };
        break;
    case ST:
        did = (struct event){ r.pc, r.word, PROGRESS, MEMORY, n(r.word), r.value };
        break;
    case JZ:
        if (r.value)
            did = (struct event){ r.pc, r.word, PROGRESS, JUMP, n(r.word), 0 };
        break;
    case HALT:
        did.status = HALTED;
        break;
    }
    return did;
}

/* The comparison. */

static bool same(const struct event *a, const struct event *b)
{
    return a->pc == b->pc && a->word == b->word && a->status == b->status && a->what == b->what && a->where == b->where &&
           a->value == b->value;
}

static void show_effect(const struct event *e)
{
    if (e->status == FAULT)
        printf("fault");
    else if (e->what == REGISTER)
        printf("r%u=%04x", e->where, e->value);
    else if (e->what == MEMORY)
        printf("[%u]=%04x", e->where, e->value);
    else if (e->what == JUMP)
        printf("jump %u", e->where);
    else
        printf("nothing");
}

/* Reads the hexadecimal words of the program, and returns how many there are. */
static unsigned read_program(uint16_t program[256])
{
    unsigned count = 0;
    for (unsigned word; count < 256 && scanf("%4x", &word) == 1;)
        program[count++] = (uint16_t)word;
    return count;
}

int main(int argc, char **argv)
{
    const bool forwards = argc != 3 || strcmp(argv[1], "without-forwarding") != 0;
    const unsigned long limit = argc == 3 ? strtoul(argv[2], NULL, 10) : 1000000;
    uint16_t program[256];
    const unsigned count = read_program(program);

    struct cpu cpu = { 0 };
    struct pipeline now = { .forwards = forwards };
    unsigned long retired = 0, cycles = 0;
    const char *end = NULL;
    while (!end) {
        if (++cycles > 3 * (retired + 2)) { /* no instruction needs more than two cycles of its own */
            fprintf(stderr, "compare: nothing retires any more in cycle %lu\n", cycles);
            return 2;
        }
        const struct slot fetched = fetch(&now, program, count);
        if (now.r.valid) {
            const struct event did = retire(&now), should = step(&cpu, program, count);
            if (did.status == HALTED && memcmp(cpu.reg, now.reg, sizeof cpu.reg) != 0) {
                printf("differs at %u: %04x ", did.pc, did.word);
                show_effect(&did);
                printf(" instead of ");
                show_effect(&should);
                putchar('\n');
                return 1;
            }
            retired += did.status != FAULT;
            end = did.status == FAULT ? "fault" : did.status == HALTED ? "halt" : retired == limit ? "limit" : NULL;
        }
        now = tick(&now, fetched);
    }
    if (argc == 3)
        printf("%s\nretired %lu\ncycles %lu\nstalls %u\ndiscarded %u\n", end, retired, cycles, now.stalls, now.discarded);
    else
        printf("%lu %lu\n", retired, cycles);
    return 0;
}
