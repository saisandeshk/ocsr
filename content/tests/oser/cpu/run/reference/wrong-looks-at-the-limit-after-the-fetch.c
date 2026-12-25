#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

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

static void show(unsigned pc, uint16_t word, const struct trace *t)
{
    printf("%u %04x", pc, word);
    if (t->effect == REGISTER) {
        printf(" r%u=%04x", t->where, t->value);
    } else if (t->effect == MEMORY) {
        printf(" [%u]=%04x", t->where, t->value);
    } else if (t->effect == BRANCH && t->value) {
        printf(" jump %u", t->where);
    }
    putchar('\n');
}

/* Runs until something stops it, and says what. */
static const char *run(struct machine *m, const uint16_t *program, size_t count, unsigned long limit, unsigned long *retired)
{
    for (*retired = 0;; ++*retired) {
        unsigned pc = m->pc;
        struct trace t;
        struct machine before = *m;
        enum status s = step(m, program, count, &t);
        if (s == FAULT) {
            return "fault";
        }
        if (*retired == limit) {
            *m = before;
            return "limit";
        }
        show(pc, program[pc], &t);
        if (s == HALTED) {
            ++*retired;
            return "halt";
        }
    }
    return "limit";
}

int main(int argc, char **argv)
{
    static struct machine m;
    uint16_t program[256];
    size_t count = 0;
    unsigned word;
    if (argc != 2) {
        fputs("usage: run <limit>\n", stderr);
        return 2;
    }
    while (count < 256 && scanf("%4x", &word) == 1) {
        program[count++] = (uint16_t)word;
    }
    unsigned long retired;
    const char *reason = run(&m, program, count, strtoul(argv[1], NULL, 10), &retired);
    printf("%s after %lu\npc %u\n", reason, retired, m.pc);
    printf("r0=%04x r1=%04x r2=%04x r3=%04x\n", m.r[0], m.r[1], m.r[2], m.r[3]);
    for (int i = 0; i < 256; i++) {
        if (m.data[i] != 0) {
            printf("[%d]=%04x\n", i, m.data[i]);
        }
    }
    return 0;
}
