/* The pipelined CPU of the steps before: its whole state, and what a clock edge makes of it. */
#ifndef PIPELINE_H
#define PIPELINE_H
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

/* The state after the next edge. */
struct cpu tick(const struct cpu *now, const uint16_t *program, size_t count);

/* One line: the cycle, and the PC in each stage. */
void show(FILE *to, unsigned long cycle, const struct cpu *now);

#endif
