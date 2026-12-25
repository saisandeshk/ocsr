#include "module.h"

#include <stdio.h>
#include <stdlib.h>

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

/* A whole file as a string, or NULL. */
static char *read_file(const char *path)
{
    FILE *f = fopen(path, "r");
    if (!f)
        return NULL;
    size_t size = 0, room = 4096;
    char *text = malloc(room);
    while (text) {
        size += fread(text + size, 1, room - size - 1, f);
        if (size < room - 1)
            break;
        char *more = realloc(text, room *= 2);
        if (!more)
            free(text);
        text = more;
    }
    if (text && ferror(f)) {
        free(text);
        text = NULL;
    }
    if (text)
        text[size] = '\0';
    fclose(f);
    return text;
}

static void show_map(const struct module *modules, size_t count, const struct image *image)
{
    size_t base = 0;
    for (const struct module *m = modules; m < modules + count; base += m->word_count, m++)
        for (size_t i = 0; i < m->definition_count; i++) {
            const struct symbol *s = &m->definitions[i];
            printf("symbol %s %zu + %u = %zu\n", s->name, base, s->offset, base + s->offset);
        }
    base = 0;
    for (const struct module *m = modules; m < modules + count; base += m->word_count, m++)
        for (size_t i = 0; i < m->patch_count; i++) {
            const struct symbol *p = &m->patches[i];
            printf("patch %zu %04x %s\n", base + p->offset, image->words[base + p->offset], p->name);
        }
    printf("image");
    for (size_t i = 0; i < image->count; i++)
        printf(" %04x", image->words[i]);
    putchar('\n');
}

static void run(const struct image *image)
{
    struct machine m = { .pc = 0 };
    enum status status = PROGRESS;
    printf("visited");
    while (status == PROGRESS) {
        unsigned pc = m.pc;
        struct trace t;
        status = step(&m, image->words, image->count, &t);
        if (status != FAULT)
            printf(" %u", pc);
    }
    printf("\n%s\n", status == HALTED ? "halt" : "fault");
    for (int i = 0; i < 256; i++)
        if (m.data[i] != 0)
            printf("[%d]=%04x\n", i, m.data[i]);
}

/* Reads and assembles all files. False when one of them is wrong, after saying which. */
static bool assemble_all(char **paths, size_t count, struct module *to)
{
    for (size_t i = 0; i < count; i++) {
        char *text = read_file(paths[i]);
        if (!text) {
            perror(paths[i]);
            return false;
        }
        int line = assemble(text, &to[i]);
        free(text);
        if (line != 0) {
            printf("error %s %d\n", paths[i], line);
            return false;
        }
    }
    return true;
}

int main(int argc, char **argv)
{
    if (argc < 2) {
        fputs("usage: image file...\n", stderr);
        return 2;
    }
    size_t count = (size_t)argc - 1;
    struct module *modules = calloc(count, sizeof *modules);
    if (!modules) {
        perror("image");
        return 1;
    }
    struct image image;
    bool ok = assemble_all(argv + 1, count, modules);
    if (ok && !link_modules(modules, count, &image)) {
        puts("error");
        ok = false;
    }
    if (ok) {
        show_map(modules, count, &image);
        run(&image);
    }
    free(modules);
    return ok ? 0 : 1;
}
