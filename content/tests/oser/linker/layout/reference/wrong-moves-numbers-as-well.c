#include "module.h"

#include <string.h>

/* Looks a name up in all modules. Returns how often it is defined. */
static size_t look_up(const struct module *modules, size_t count, const char *name, size_t *address)
{
    size_t found = 0, base = 0;
    for (const struct module *m = modules; m < modules + count; m++) {
        for (size_t i = 0; i < m->definition_count; i++)
            if (strcmp(m->definitions[i].name, name) == 0) {
                *address = base + m->definitions[i].offset;
                found++;
            }
        base += m->word_count;
    }
    return found;
}

/* Whether all definitions are in their module, and none of them exists twice. */
static bool are_sound(const struct module *modules, size_t count)
{
    for (const struct module *m = modules; m < modules + count; m++)
        for (size_t i = 0; i < m->definition_count; i++) {
            const struct symbol *s = &m->definitions[i];
            size_t address;
            if (s->offset >= m->word_count || look_up(modules, count, s->name, &address) != 1)
                return false;
        }
    return true;
}

/* A JZ whose target is still blank. The register may be any, the two bits behind it are never used. */
static bool can_be_patched(uint16_t word)
{
    return (word & 0xF3FF) == 0x5000;
}

bool link_modules(const struct module *modules, size_t count, struct image *to)
{
    struct image image = { .count = 0 };
    if (!are_sound(modules, count))
        return false;
    for (const struct module *m = modules; m < modules + count; m++) {
        if (m->word_count > MAX_WORDS - image.count)
            return false;
        uint16_t *words = image.words + image.count; /* those of this module */
        memcpy(words, m->words, m->word_count * sizeof *words);
        image.count += m->word_count;

        /* A target of 0 leaves the word as it was, so the word does not show that it has been patched. */
        bool done[MAX_WORDS] = { false };
        for (size_t i = 0; i < m->patch_count; i++) {
            size_t site = m->patches[i].offset, target;
            if (site >= m->word_count || done[site] || !can_be_patched(words[site]))
                return false;
            if (look_up(modules, count, m->patches[i].name, &target) == 0 || target >= MAX_WORDS)
                return false;
            words[site] |= (uint16_t)target;
            done[site] = true;
        }
        for (size_t i = 0; i < m->word_count; i++)
            if (words[i] >> 12 == 5 && !done[i])
                words[i] += (uint16_t)(words - image.words);
    }
    *to = image;
    return true;
}
