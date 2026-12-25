#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct machine {
    uint16_t r[4];
    unsigned pc;
    uint16_t data[256];
};

enum status { PROGRESS, HALTED, FAULT };
enum effect { NO_EFFECT, REGISTER, MEMORY, BRANCH };

struct trace {
    enum effect effect;
    unsigned where; /* the register, the data word, or the next PC */
    uint16_t value; /* what was written, or 1 for a branch taken */
};

/* From decode.c. */
enum op { NOP, LDI, ADD, LD, ST, JZ, HALT };
struct instruction {
    enum op op;
    unsigned x, y, n;
};
bool decode(uint16_t word, struct instruction *to);

/* Runs the instruction at the PC. The program has count words. */
enum status step(struct machine *m, const uint16_t *program, size_t count, struct trace *t)
{
    (void)m, (void)program, (void)count, (void)t;
    return FAULT;
}
