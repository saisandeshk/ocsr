#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

/* From object.c. */
enum { MAX_WORDS = 256, MAX_NAME = 31 };

struct symbol {
    char name[MAX_NAME + 1];
    unsigned offset; /* of a word in its module */
};

struct module {
    uint16_t words[MAX_WORDS];
    size_t word_count;
    struct symbol definitions[MAX_WORDS]; /* in the order of the text */
    size_t definition_count;
    struct symbol patches[MAX_WORDS]; /* in the order of the words */
    size_t patch_count;
};
int assemble(const char *text, struct module *to);

/* From layout.c. */
struct image {
    uint16_t words[MAX_WORDS];
    size_t count;
};
bool link_modules(const struct module *modules, size_t count, struct image *to);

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

int main(int argc, char **argv)
{
    /* ./image a.s b.s */
    (void)argc, (void)argv;
    return 0;
}
