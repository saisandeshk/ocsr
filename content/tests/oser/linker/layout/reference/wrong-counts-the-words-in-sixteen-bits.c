#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct symbol {
    const char *name;
    size_t offset; /* a word of the module */
};
struct module {
    const uint16_t *words;
    size_t count;
    const struct symbol *definitions;
    size_t definition_count;
    const struct symbol *patches; /* jumps to a name */
    size_t patch_count;
};
enum link_result {
    LINKED,
    TOO_LARGE,  /* more than 256 words */
    BAD_OFFSET, /* a definition or a patch outside of its module */
    DUPLICATE,  /* a name that is defined twice */
    UNRESOLVED, /* a patch with a name that nobody defines */
    BAD_PATCH   /* no JZ with a blank low byte, or patched twice */
};

/* How many of the definitions have this name. The address of the last of them goes to *to. */
static unsigned look_up(const struct module *modules, size_t count, const char *name, size_t *to)
{
    unsigned found = 0;
    size_t base = 0;
    for (size_t i = 0; i < count; base += modules[i++].count)
        for (size_t d = 0; d < modules[i].definition_count; d++)
            if (strcmp(modules[i].definitions[d].name, name) == 0) {
                *to = base + modules[i].definitions[d].offset;
                found++;
            }
    return found;
}

/* Puts the modules one behind the other into image and sets *size to the number of words. After an error both stay as
   they are. */
enum link_result link_modules(const struct module *modules, size_t count, uint16_t image[256], size_t *size)
{
    uint16_t total = 0;
    for (size_t i = 0; i < count; i++)
        total = (uint16_t)(total + modules[i].count);
    if (total > 256)
        return TOO_LARGE;

    size_t to = 0;
    for (size_t i = 0; i < count; i++)
        for (size_t n = 0; n < modules[i].definition_count; n++) {
            const struct symbol *d = &modules[i].definitions[n];
            if (d->offset >= modules[i].count)
                return BAD_OFFSET;
            if (look_up(modules, count, d->name, &to) > 1)
                return DUPLICATE;
        }

    uint16_t result[256]; /* nobody sees it before all is well */
    bool patched[256] = { false };
    size_t base = 0;
    for (size_t i = 0; i < count; base += modules[i++].count) {
        memcpy(result + base, modules[i].words, modules[i].count * sizeof *result);
        for (size_t n = 0; n < modules[i].patch_count; n++) {
            const struct symbol *p = &modules[i].patches[n];
            if (p->offset >= modules[i].count)
                return BAD_OFFSET;
            if (look_up(modules, count, p->name, &to) == 0)
                return UNRESOLVED;
            if (patched[base + p->offset] || (modules[i].words[p->offset] & 0xf3ff) != 0x5000)
                return BAD_PATCH;
            patched[base + p->offset] = true;
            result[base + p->offset] |= (uint16_t)to;
        }
    }
    memcpy(image, result, total * sizeof *image);
    *size = total;
    return LINKED;
}
