#include "module.h"

#include <stdbool.h>
#include <string.h>

/* A word of the source. */
struct token {
    const char *at;
    size_t length;
};

enum form { ALONE, REGISTER_BYTE, TWO_REGISTERS, REGISTER_TARGET };

static const struct operation {
    const char *name;
    unsigned code;
    enum form form;
} operations[] = {
    { "NOP", 0, ALONE },          { "LDI", 1, REGISTER_BYTE },  { "ADD", 2, TWO_REGISTERS }, { "LD", 3, REGISTER_BYTE },
    { "ST", 4, REGISTER_BYTE },   { "JZ", 5, REGISTER_TARGET }, { "HALT", 15, ALONE },
};

/* ---- The words of a line ---- */

static bool is_blank(char c)
{
    return c == ' ' || (c >= '\t' && c <= '\r' && c != '\n');
}

/* Splits a line into its words and goes on to the next line. Counts all words, but keeps only the first `room`. */
static size_t split(const char **text, struct token *to, size_t room)
{
    const char *p = *text;
    size_t count = 0;
    for (;;) {
        while (is_blank(*p))
            p++;
        if (*p == '\0' || *p == '\n')
            break;
        const char *begin = p;
        while (*p != '\0' && *p != '\n' && !is_blank(*p))
            p++;
        if (count < room)
            to[count] = (struct token){ begin, (size_t)(p - begin) };
        count++;
    }
    *text = *p == '\n' ? p + 1 : p;
    return count;
}

static bool is_letter(char c)
{
    return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z');
}

static bool is_digit(char c)
{
    return c >= '0' && c <= '9';
}

static bool read_name(struct token t, char *to)
{
    if (t.length == 0 || t.length > MAX_NAME || !is_letter(t.at[0]))
        return false;
    for (size_t i = 0; i < t.length; i++)
        if (!is_letter(t.at[i]) && !is_digit(t.at[i]))
            return false;
    memcpy(to, t.at, t.length);
    to[t.length] = '\0';
    return true;
}

static bool read_register(struct token t, unsigned *to)
{
    if (t.length != 2 || t.at[0] != 'r' || t.at[1] < '0' || t.at[1] > '3')
        return false;
    *to = (unsigned)(t.at[1] - '0');
    return true;
}

static bool read_byte(struct token t, unsigned *to)
{
    unsigned value = 0;
    for (size_t i = 0; i < t.length; i++) {
        if (!is_digit(t.at[i]))
            return false;
        value = value * 10 + (unsigned)(t.at[i] - '0');
        if (value > 255)
            return false;
    }
    *to = value;
    return true;
}

/* ---- One line ---- */

static bool define(struct module *m, struct token name)
{
    struct symbol new = { .offset = (unsigned)m->word_count };
    if (m->definition_count == MAX_WORDS || !read_name(name, new.name))
        return false;
    for (size_t i = 0; i < m->definition_count; i++)
        if (strcmp(m->definitions[i].name, new.name) == 0)
            return false;
    m->definitions[m->definition_count++] = new;
    return true;
}

static bool emit(struct module *m, const struct token *t, size_t count)
{
    const struct operation *op = NULL;
    for (size_t i = 0; i < sizeof operations / sizeof *operations && !op; i++)
        if (strlen(operations[i].name) == t[0].length && memcmp(operations[i].name, t[0].at, t[0].length) == 0)
            op = &operations[i];
    if (!op || count != (op->form == ALONE ? 1 : 3) || m->word_count == MAX_WORDS)
        return false;

    unsigned x = 0, y = 0, n = 0;
    if (op->form != ALONE && !read_register(t[1], &x))
        return false;
    if (op->form == TWO_REGISTERS && !read_register(t[2], &y))
        return false;
    if (op->form == REGISTER_TARGET && is_letter(t[2].at[0])) {
        struct symbol patch = { .offset = (unsigned)m->word_count };
        if (!read_name(t[2], patch.name))
            return false;
        bool known = false;
        for (size_t i = 0; i < m->definition_count; i++)
            if (strcmp(m->definitions[i].name, patch.name) == 0) {
                n = m->definitions[i].offset;
                known = true;
            }
        if (!known)
            m->patches[m->patch_count++] = patch;
    } else if ((op->form == REGISTER_BYTE || op->form == REGISTER_TARGET) && !read_byte(t[2], &n)) {
        return false;
    }
    m->words[m->word_count++] = (uint16_t)(op->code << 12 | x << 10 | y << 8 | n);
    return true;
}

int assemble(const char *text, struct module *to)
{
    int open = 0; /* the line of the first label that has no instruction yet */
    to->word_count = to->definition_count = to->patch_count = 0;
    for (int line = 1; *text != '\0'; line++) {
        struct token t[3];
        size_t count = split(&text, t, 3);
        if (count == 0)
            continue;
        if (t[0].at[t[0].length - 1] == ':') {
            t[0].length--;
            if (count > 1 || !define(to, t[0]))
                return line;
            if (!open)
                open = line;
        } else {
            if (!emit(to, t, count))
                return line;
            open = 0;
        }
    }
    if (!open && to->word_count == 0)
        return 1;
    return open;
}
