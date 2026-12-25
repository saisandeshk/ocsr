#include <stddef.h>
#include <stdint.h>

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

/* Puts the modules one behind the other into image and sets *size to the number of words.
   After an error both stay as they are. */
enum link_result link_modules(const struct module *modules, size_t count,
                              uint16_t image[256], size_t *size)
{
    (void)modules, (void)count, (void)image, (void)size;
    return UNRESOLVED;
}
