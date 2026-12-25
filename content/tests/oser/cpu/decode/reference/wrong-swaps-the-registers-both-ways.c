#include <stdbool.h>
#include <stdint.h>

enum op { NOP, LDI, ADD, LD, ST, JZ, HALT };

struct instruction {
    enum op op;
    unsigned x, y, n;
};

uint16_t encode(struct instruction i)
{
    unsigned high = i.op == HALT ? 0xF : (unsigned)i.op;
    return i.op == ADD ? (uint16_t)(high << 12 | i.y << 10 | i.x << 8) : (uint16_t)(high << 12 | i.x << 10 | i.n);
}

bool decode(uint16_t word, struct instruction *to)
{
    unsigned high = word >> 12;
    if (high > JZ && high != 0xF) {
        return false;
    }
    struct instruction i = { .op = high == 0xF ? HALT : (enum op)high };
    if (i.op != NOP && i.op != HALT) {
        i.x = word >> 10 & 3;
        if (i.op == ADD) {
            i.x = word >> 8 & 3;
            i.y = word >> 10 & 3;
        } else {
            i.n = word & 0xFF;
        }
    }
    *to = i;
    return encode(i) == word; /* bits that no field has taken are lost, and then the words differ */
}
