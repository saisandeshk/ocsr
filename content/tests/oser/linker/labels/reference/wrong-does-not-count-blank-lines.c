#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { WORDS = 256 };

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

struct label {
    struct token name;
    size_t offset; /* of the instruction it names */
    int line;
};

struct labels {
    struct label *list;
    size_t count, room;
};

/* What is wrong and where. Without a reason nothing is. */
struct error {
    const char *reason;
    int line;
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

static bool same(struct token a, struct token b)
{
    return a.length == b.length && memcmp(a.at, b.at, a.length) == 0;
}

static bool is_letter(char c)
{
    return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z');
}

static bool is_digit(char c)
{
    return c >= '0' && c <= '9';
}

static bool is_name(struct token t)
{
    for (size_t i = 0; i < t.length; i++)
        if (!is_letter(t.at[i]) && !is_digit(t.at[i]))
            return false;
    return t.length > 0 && is_letter(t.at[0]);
}

static bool is_label(struct token t)
{
    return t.at[t.length - 1] == ':';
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

/* ---- The two passes ---- */

static const struct label *find_label(const struct labels *labels, struct token name)
{
    for (size_t i = 0; i < labels->count; i++)
        if (same(labels->list[i].name, name))
            return &labels->list[i];
    return NULL;
}

static void add_label(struct labels *labels, struct label new)
{
    if (labels->count == labels->room) {
        labels->room = labels->room ? 2 * labels->room : 16;
        labels->list = realloc(labels->list, labels->room * sizeof *labels->list);
        if (!labels->list) {
            perror("labels");
            exit(1);
        }
    }
    labels->list[labels->count++] = new;
}

/* The first pass: where each label is. The instructions are only counted. */
static struct error find_labels(const char *text, struct labels *labels)
{
    size_t offset = 0;
    for (int line = 1; *text != '\0'; line++) {
        struct token t[1];
        size_t count = split(&text, t, 1);
        if (count == 0) {
            line--;
            continue;
        }
        if (!is_label(t[0])) {
            if (offset++ == WORDS)
                return (struct error){ "there are more than 256 instructions", line };
            continue;
        }
        struct token name = { t[0].at, t[0].length - 1 };
        if (count > 1 || !is_name(name))
            return (struct error){ "a label is a letter, then letters or digits, then a colon", line };
        if (find_label(labels, name))
            return (struct error){ "this label exists already", line };
        add_label(labels, (struct label){ name, offset, line });
    }
    for (size_t i = 0; i < labels->count; i++)
        if (labels->list[i].offset == offset)
            return (struct error){ "no instruction follows this label", labels->list[i].line };
    return (struct error){ .reason = NULL };
}

static const char *translate(const struct token *t, size_t count, const struct labels *labels, uint16_t *word)
{
    const struct operation *op = NULL;
    for (size_t i = 0; i < sizeof operations / sizeof *operations && !op; i++)
        if (same(t[0], (struct token){ operations[i].name, strlen(operations[i].name) }))
            op = &operations[i];
    if (!op)
        return "there is no such operation";
    if (count != (op->form == ALONE ? 1 : 3))
        return "it has another number of operands";

    unsigned x = 0, y = 0, n = 0;
    if (op->form != ALONE && !read_register(t[1], &x))
        return "a register is r0, r1, r2 or r3";
    if (op->form == TWO_REGISTERS && !read_register(t[2], &y))
        return "a register is r0, r1, r2 or r3";
    if (op->form == REGISTER_TARGET && is_name(t[2])) {
        const struct label *target = find_label(labels, t[2]);
        if (!target)
            return "there is no such label";
        n = (unsigned)target->offset;
    } else if ((op->form == REGISTER_BYTE || op->form == REGISTER_TARGET) && !read_byte(t[2], &n)) {
        return "a number has only digits and is at most 255";
    }
    *word = (uint16_t)(op->code << 12 | x << 10 | y << 8 | n);
    return NULL;
}

/* The second pass: the words. There is room for all, since the first pass has counted them. */
static struct error translate_all(const char *text, const struct labels *labels, uint16_t *words, size_t *count)
{
    *count = 0;
    for (int line = 1; *text != '\0'; line++) {
        struct token t[3];
        size_t found = split(&text, t, 3);
        if (found == 0)
            line--;
        if (found == 0 || is_label(t[0]))
            continue;
        const char *reason = translate(t, found, labels, &words[(*count)++]);
        if (reason)
            return (struct error){ reason, line };
    }
    return (struct error){ .reason = NULL };
}

/* Everything on standard input. */
static char *read_all(void)
{
    size_t size = 0, room = 0;
    char *text = NULL;
    do {
        room = room ? 2 * room : 4096;
        text = realloc(text, room);
        if (!text) {
            perror("labels");
            exit(1);
        }
        size += fread(text + size, 1, room - size - 1, stdin);
    } while (size == room - 1);
    text[size] = '\0';
    return text;
}

int main(void)
{
    char *text = read_all();
    struct labels labels = { 0 };
    uint16_t words[WORDS];
    size_t count = 0;
    struct error e = find_labels(text, &labels);
    if (!e.reason)
        e = translate_all(text, &labels, words, &count);
    if (e.reason) {
        printf("error %d\n", e.line);
        fprintf(stderr, "line %d: %s\n", e.line, e.reason);
    } else {
        for (size_t i = 0; i < count; i++)
            printf("%s%04x", i ? " " : "", words[i]);
        putchar('\n');
    }
    free(labels.list);
    free(text);
    return 0;
}
