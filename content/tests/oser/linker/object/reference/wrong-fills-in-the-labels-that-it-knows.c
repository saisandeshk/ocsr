#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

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
struct symbol {
    char *name;
    unsigned offset, line;
};
struct symbols {
    struct symbol *at;
    size_t count, room;
};

struct module {
    const char *file;
    uint16_t words[256];
    unsigned count;
    struct symbols definitions, patches;
};

static void add(struct symbols *all, const char *name, unsigned offset, unsigned line)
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
    all->at[all->count++] = (struct symbol){ copy, offset, line };
}

static const struct symbol *find(const struct symbols *all, const char *name)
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
static void add_instruction(struct module *m, char *tokens[], unsigned count, unsigned line)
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
static void assemble(const char *file, struct module *m)
{
    *m = (struct module){ .file = file };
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
        const struct symbol *last = &m->definitions.at[m->definitions.count - 1];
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

static void release(struct module *m)
{
    for (struct symbols *s = &m->definitions; s; s = s == &m->definitions ? &m->patches : NULL) {
        for (size_t i = 0; i < s->count; i++)
            free(s->at[i].name);
        free(s->at);
    }
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        fputs("usage: object FILE\n", stderr);
        return 2;
    }
    struct module m;
    assemble(argv[1], &m);
    size_t left = 0;
    for (size_t i = 0; i < m.patches.count; i++) {
        const struct symbol *target = find(&m.definitions, m.patches.at[i].name);
        if (target)
            m.words[m.patches.at[i].offset] |= (uint16_t)target->offset;
        else
            m.patches.at[left++] = m.patches.at[i];
    }
    m.patches.count = left;
    printf("words");
    for (unsigned i = 0; i < m.count; i++)
        printf(" %04x", m.words[i]);
    putchar('\n');
    for (size_t i = 0; i < m.definitions.count; i++)
        printf("define %s %u\n", m.definitions.at[i].name, m.definitions.at[i].offset);
    for (size_t i = 0; i < m.patches.count; i++)
        printf("patch %u %s\n", m.patches.at[i].offset, m.patches.at[i].name);
    release(&m);
    return 0;
}
