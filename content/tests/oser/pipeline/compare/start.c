#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

/* From step.c of the CPU. */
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
enum status step(struct machine *m, const uint16_t *program, size_t count, struct trace *t);

/* What the pipeline has in R. */
struct retired {
    enum status status;
    unsigned pc;
    uint16_t word;
    struct trace trace;
};

/* Runs one instruction on the sequential CPU. True when it is the one that the pipeline has retired. */
bool follow(struct machine *m, const uint16_t *program, size_t count, const struct retired *r)
{
    (void)m, (void)program, (void)count, (void)r;
    return false;
}

int main(int argc, char **argv)
{
    /* ./compare [limit]. Hexadecimal words on standard input. */
    (void)argc, (void)argv;
    return 0;
}
