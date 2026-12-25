#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

uint16_t alu(uint16_t a, uint16_t b, bool copy_b);

enum op { NOP, LDI, ADD, LD, ST, JZ, HALT };
struct instruction {
    enum op op;
    unsigned x, y, n;
};
bool decode(uint16_t word, struct instruction *to);

struct machine {
    uint16_t r[4];
    unsigned pc;
    uint16_t data[256];
};

enum status { PROGRESS, HALTED, FAULT };
enum effect { NO_EFFECT, REGISTER, MEMORY, BRANCH };

struct trace {
    enum effect effect;
    unsigned where;
    uint16_t value;
};

enum status step(struct machine *m, const uint16_t *program, size_t count, struct trace *t)
{
    struct instruction i;
    if (m->pc >= count || !decode(program[m->pc], &i)) {
        return FAULT;
    }
    /* What it will do is worked out first, and changes the machine only below. */
    unsigned next = m->pc + 1;
    uint16_t x = m->r[i.x];
    *t = (struct trace){ .effect = NO_EFFECT };
    switch (i.op) {
    case NOP:
        break;
    case HALT:
        return HALTED;
    case LDI:
        *t = (struct trace){ REGISTER, i.x, (uint16_t)i.n };
        break;
    case ADD:
        *t = (struct trace){ REGISTER, i.x, alu(x, m->r[i.y], false) };
        break;
    case LD:
        *t = (struct trace){ REGISTER, i.x, m->data[i.n] };
        break;
    case ST:
        *t = (struct trace){ MEMORY, i.n, x };
        break;
    case JZ:
        next = (x & 0xff) == 0 ? i.n : next;
        *t = (struct trace){ BRANCH, next, (x & 0xff) == 0 };
        break;
    }
    if (t->effect == REGISTER) {
        m->r[t->where] = t->value;
    } else if (t->effect == MEMORY) {
        m->data[t->where] = t->value;
    }
    m->pc = next;
    return PROGRESS;
}
