/* What the assembler hands to the linker. */
#ifndef MODULE_H
#define MODULE_H
#include <stddef.h>
#include <stdint.h>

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
    struct symbol patches[MAX_WORDS]; /* where a word needs the address of a name */
    size_t patch_count;
};

/* Translates a whole text. Returns 0, or the number of the first wrong line, counted from 1. */
int assemble(const char *text, struct module *to);

#endif
