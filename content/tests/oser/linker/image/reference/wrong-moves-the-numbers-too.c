#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* The assembler. */

#define SPACE " \t\n\v\f\r"

static const struct operation {
    const char *name;
    unsigned code;
    const char *operands; /* x and y are registers, n is a byte */
} operations[] = {
    { "NOP", 0, "" }, { "LDI", 1, "xn" }, { "ADD", 2, "xy" }, { "LD", 3, "xn" },
    { "ST", 4, "xn" }, { "JZ", 5, "xn" }, { "HALT", 15, "" },
};

/* Says where a file is wrong, and ends the program. */
static _Noreturn void fail(const char *file, unsigned line, const char *why, const char *token)
{
    fprintf(stderr, "%s:%u: %s: \"%s\"\n", file, line, why, token);
    exit(1);
}

/* Cuts a line at its white space. No line has more than three tokens, so it is enough to see that there is a fourth. */
static unsigned split(char *line, char *tokens[4])
{
    unsigned count = 0;
    for (char *t = strtok(line, SPACE); t && count < 4; t = strtok(NULL, SPACE))
        tokens[count++] = t;
    return count;
}

static bool parse_register(const char *token, unsigned *to)
{
    if (token[0] != 'r' || token[1] < '0' || token[1] > '3' || token[2])
        return false;
    *to = (unsigned)(token[1] - '0');
    return true;
}

static bool parse_byte(const char *token, unsigned *to)
{
    *to = 0;
    for (const char *c = token; *c; c++) {
        if (*c < '0' || *c > '9')
            return false;
        *to = *to * 10 + (unsigned)(*c - '0');
        if (*to > 255)
            return false;
    }
    return *token;
}

/* A name and the word that it belongs to: a label, or a jump to one. */
struct label {
    char *name;
    unsigned offset, line;
};
struct labels {
    struct label *at;
    size_t count, room;
};

struct source {
    const char *file;
    uint16_t words[256];
    unsigned count;
    struct labels definitions, patches;
};

static void add(struct labels *all, const char *name, unsigned offset, unsigned line)
{
    if (all->count == all->room) {
        all->room = 2 * all->room + 16;
        all->at = realloc(all->at, all->room * sizeof *all->at);
    }
    char *copy = strdup(name);
    if (!all->at || !copy) {
        perror("memory");
        exit(1);
    }
    all->at[all->count++] = (struct label){ copy, offset, line };
}

static const struct label *find(const struct labels *all, const char *name)
{
    for (size_t i = 0; i < all->count; i++)
        if (strcmp(all->at[i].name, name) == 0)
            return &all->at[i];
    return NULL;
}

/* A letter, and then letters or digits. */
static bool is_name(const char *token, size_t length)
{
    static const char letters[] = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
    return length > 0 && strspn(token, letters) >= length && (*token < '0' || *token > '9');
}

/* Adds the word of an instruction. A jump to a label gets a zero in its low byte, and an entry among the patches. */
static void add_instruction(struct source *m, char *tokens[], unsigned count, unsigned line)
{
    const struct operation *o = operations, *end = operations + sizeof operations / sizeof *operations;
    while (o < end && strcmp(o->name, tokens[0]) != 0)
        o++;
    if (o == end)
        fail(m->file, line, "not an operation", tokens[0]);
    if (count - 1 != strlen(o->operands))
        fail(m->file, line, "the wrong number of operands for", tokens[0]);
    if (m->count == 256)
        fail(m->file, line, "there is no room for more than 256 words", tokens[0]);

    unsigned x = 0, y = 0, n = 0;
    for (unsigned i = 1; i < count; i++) {
        const char *token = tokens[i];
        if (o->operands[i - 1] != 'n') {
            if (!parse_register(token, i == 1 ? &x : &y))
                fail(m->file, line, "not a register", token);
        } else if (strcmp(o->name, "JZ") == 0 && is_name(token, strlen(token))) {
            add(&m->patches, token, m->count, line);
        } else if (!parse_byte(token, &n)) {
            fail(m->file, line, "not a number from 0 to 255", token);
        }
    }
    m->words[m->count++] = (uint16_t)(o->code << 12 | x << 10 | y << 8 | n);
}

/* Reads a file. If anything in it is wrong, the program ends here. */
static void assemble(const char *file, struct source *m)
{
    *m = (struct source){ .file = file };
    FILE *in = fopen(file, "r");
    if (!in) {
        perror(file);
        exit(1);
    }
    char *text = NULL;
    size_t room = 0;
    for (unsigned line = 1; getline(&text, &room, in) >= 0; line++) {
        char *tokens[4];
        const unsigned count = split(text, tokens);
        if (count == 0)
            continue;
        const size_t length = strlen(tokens[0]) - 1;
        if (count > 1 || tokens[0][length] != ':') {
            add_instruction(m, tokens, count, line);
            continue;
        }
        tokens[0][length] = '\0';
        if (!is_name(tokens[0], length))
            fail(file, line, "not a label", tokens[0]);
        if (find(&m->definitions, tokens[0]))
            fail(file, line, "this label is there already", tokens[0]);
        add(&m->definitions, tokens[0], m->count, line);
    }
    if (m->definitions.count > 0) {
        const struct label *last = &m->definitions.at[m->definitions.count - 1];
        if (last->offset == m->count)
            fail(file, last->line, "no instruction comes behind this label", last->name);
    }
    if (m->count == 0) {
        fprintf(stderr, "%s: there is no instruction\n", file);
        exit(1);
    }
    free(text);
    fclose(in);
}

static void release(struct source *m)
{
    for (struct labels *s = &m->definitions; s; s = s == &m->definitions ? &m->patches : NULL) {
        for (size_t i = 0; i < s->count; i++)
            free(s->at[i].name);
        free(s->at);
    }
}

/* The linker. */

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
    size_t total = 0;
    for (size_t i = 0; i < count; i++) {
        total += modules[i].count;
        if (total > 256)
            return TOO_LARGE;
    }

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
    base = 0;
    for (size_t i = 0; i < count; base += modules[i++].count)
        for (size_t w = base; w < base + modules[i].count; w++)
            if (result[w] >> 12 == 5 && !patched[w])
                result[w] = (uint16_t)(result[w] + base);
    memcpy(image, result, total * sizeof *image);
    *size = total;
    return LINKED;
}

/* The labels as the linker wants them. */
static struct symbol *symbols(const struct labels *from)
{
    struct symbol *to = malloc((from->count + 1) * sizeof *to);
    if (!to) {
        perror("memory");
        exit(1);
    }
    for (size_t i = 0; i < from->count; i++)
        to[i] = (struct symbol){ from->at[i].name, from->at[i].offset };
    return to;
}

/* The machine. */

enum { NOP, LDI, ADD, LD, ST, JZ, HALT = 15 };

/* The fields of a word. */
static unsigned op(uint16_t word)
{
    return word >> 12;
}
static unsigned x(uint16_t word)
{
    return word >> 10 & 3;
}
static unsigned y(uint16_t word)
{
    return word >> 8 & 3;
}
static unsigned n(uint16_t word)
{
    return word & 0xff;
}

struct cpu {
    uint16_t reg[4], data[256];
    size_t pc;
};

/* Executes one instruction. All words come from the assembler, so there are no bad ones. */
static bool step(struct cpu *m, uint16_t word)
{
    const size_t next = m->pc + 1;
    m->pc = next;
    if (op(word) == LDI)
        m->reg[x(word)] = (uint16_t)n(word);
    else if (op(word) == ADD)
        m->reg[x(word)] = (uint16_t)(m->reg[x(word)] + m->reg[y(word)]);
    else if (op(word) == LD)
        m->reg[x(word)] = m->data[n(word)];
    else if (op(word) == ST)
        m->data[n(word)] = m->reg[x(word)];
    else if (op(word) == JZ && m->reg[x(word)] == 0)
        m->pc = n(word);
    return op(word) != HALT;
}

static void run(const uint16_t *image, size_t size)
{
    struct cpu m = { 0 };
    const char *end = "limit";
    printf("visited");
    for (int left = 1000; left > 0; left--) {
        if (m.pc >= size) {
            end = "fault";
            break;
        }
        printf(" %zu", m.pc);
        if (!step(&m, image[m.pc])) {
            end = "halt";
            break;
        }
    }
    printf("\n%s\n", end);
    for (int i = 0; i < 256; i++)
        if (m.data[i])
            printf("[%d]=%04x\n", i, m.data[i]);
}

/* What lies where, and which words were patched. */
static void print_map(const struct source *sources, const struct module *modules, size_t count, const uint16_t *image, size_t size)
{
    size_t base = 0;
    for (size_t i = 0; i < count; base += modules[i++].count)
        printf("module %s %zu\n", sources[i].file, base);
    base = 0;
    for (size_t i = 0; i < count; base += modules[i++].count)
        for (size_t d = 0; d < modules[i].definition_count; d++) {
            const struct symbol *s = &modules[i].definitions[d];
            printf("symbol %s %s+%zu %zu\n", s->name, sources[i].file, s->offset, base + s->offset);
        }
    base = 0;
    for (size_t i = 0; i < count; base += modules[i++].count)
        for (size_t p = 0; p < modules[i].patch_count; p++) {
            const struct symbol *s = &modules[i].patches[p];
            printf("patch %s+%zu %s %04x\n", sources[i].file, s->offset, s->name, image[base + s->offset]);
        }
    printf("image");
    for (size_t i = 0; i < size; i++)
        printf(" %04x", image[i]);
    putchar('\n');
}

int main(int argc, char **argv)
{
    if (argc < 2) {
        fputs("usage: image FILE...\n", stderr);
        return 1;
    }
    const size_t count = (size_t)argc - 1;
    struct source *sources = calloc(count, sizeof *sources);
    struct module *modules = calloc(count, sizeof *modules);
    if (!sources || !modules) {
        perror("memory");
        return 1;
    }
    for (size_t i = 0; i < count; i++) {
        struct source *s = &sources[i];
        assemble(argv[i + 1], s);
        modules[i] = (struct module){ s->words, s->count, symbols(&s->definitions), s->definitions.count, symbols(&s->patches), s->patches.count };
    }

    static const char *const reasons[] = { "", "there are more than 256 words", "a label or a jump is outside of its file", "a label is there twice",
                                           "a jump goes to a label that is nowhere", "a word that is no jump should be patched" };
    uint16_t image[256];
    size_t size;
    const enum link_result result = link_modules(modules, count, image, &size);
    if (result == LINKED) {
        print_map(sources, modules, count, image, size);
        run(image, size);
    } else {
        fprintf(stderr, "image: %s\n", reasons[result]);
    }
    for (size_t i = 0; i < count; i++) {
        free((void *)modules[i].definitions);
        free((void *)modules[i].patches);
        release(&sources[i]);
    }
    free(modules);
    free(sources);
    return result != LINKED;
}
