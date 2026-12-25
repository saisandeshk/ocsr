#include <stdbool.h>
#include <stdint.h>

enum op { NOP, LDI, ADD, LD, ST, JZ, HALT };

struct instruction {
    enum op op;
    unsigned x, y, n; /* as in the machine contract */
};

/* False when the word is no instruction. */
bool decode(uint16_t word, struct instruction *to)
{
    (void)word, (void)to;
    return false;
}

/* The word of an instruction that exists. */
uint16_t encode(struct instruction i)
{
    (void)i;
    return 0;
}
