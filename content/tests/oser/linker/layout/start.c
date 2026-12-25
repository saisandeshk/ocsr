#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* What assemble makes. */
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

struct image {
    uint16_t words[MAX_WORDS];
    size_t count;
};

/* Puts the modules one behind the other.
   False when they do not fit together. Then the image stays as it was. */
bool link_modules(const struct module *modules, size_t count, struct image *to)
{
    (void)modules, (void)count, (void)to;
    return false;
}
