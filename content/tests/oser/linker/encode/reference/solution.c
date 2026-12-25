#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* A word of the source. It points into the line, so that an error can show it. */
struct token {
    const char *at;
    size_t length;
};

enum form { ALONE, REGISTER_BYTE, TWO_REGISTERS };

static const struct operation {
    const char *name;
    unsigned code;
    enum form form;
} operations[] = {
    { "NOP", 0, ALONE },          { "LDI", 1, REGISTER_BYTE }, { "ADD", 2, TWO_REGISTERS }, { "LD", 3, REGISTER_BYTE },
    { "ST", 4, REGISTER_BYTE },   { "JZ", 5, REGISTER_BYTE },  { "HALT", 15, ALONE },
};

/* What is wrong, and the word where it is. Without a reason nothing is. */
struct error {
    const char *reason;
    struct token where;
};

static bool is_blank(char c)
{
    return c == ' ' || (c >= '\t' && c <= '\r');
}

/* Splits a line into its words. Counts all of them, but keeps only as many as there is room for. */
static size_t split(const char *line, struct token *to, size_t room)
{
    size_t count = 0;
    for (;;) {
        while (is_blank(*line))
            line++;
        if (*line == '\0')
            return count;
        const char *begin = line;
        while (*line != '\0' && !is_blank(*line))
            line++;
        if (count < room)
            to[count] = (struct token){ begin, (size_t)(line - begin) };
        count++;
    }
}

static const struct operation *find_operation(struct token t)
{
    for (size_t i = 0; i < sizeof operations / sizeof *operations; i++)
        if (strlen(operations[i].name) == t.length && memcmp(operations[i].name, t.at, t.length) == 0)
            return &operations[i];
    return NULL;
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
        if (t.at[i] < '0' || t.at[i] > '9')
            return false;
        value = value * 10 + (unsigned)(t.at[i] - '0');
        if (value > 255) /* already here, so that no number is long enough to wrap around */
            return false;
    }
    *to = value;
    return true;
}

static struct error translate(const struct token *t, size_t count, uint16_t *word)
{
    const struct operation *op = find_operation(t[0]);
    if (!op)
        return (struct error){ "there is no such operation", t[0] };
    if (count != (op->form == ALONE ? 1 : 3))
        return (struct error){ "it has another number of operands", t[0] };
    unsigned x = 0, y = 0, n = 0;
    if (op->form != ALONE && !read_register(t[1], &x))
        return (struct error){ "a register is r0, r1, r2 or r3", t[1] };
    if (op->form == TWO_REGISTERS && !read_register(t[2], &y))
        return (struct error){ "a register is r0, r1, r2 or r3", t[2] };
    if (op->form == REGISTER_BYTE && !read_byte(t[2], &n))
        return (struct error){ "a number has only digits and is at most 255", t[2] };
    *word = (uint16_t)(op->code << 12 | x << 10 | y << 8 | n);
    return (struct error){ .reason = NULL };
}

int main(void)
{
    char *line = NULL;
    size_t room = 0;
    for (int number = 1; getline(&line, &room, stdin) >= 0; number++) {
        struct token t[3];
        size_t count = split(line, t, 3);
        if (count == 0)
            continue;
        uint16_t word;
        struct error e = translate(t, count, &word);
        if (e.reason) {
            puts("error");
            fprintf(stderr, "line %d: %.*s: %s\n", number, (int)e.where.length, e.where.at, e.reason);
            break;
        }
        printf("%04x\n", word);
    }
    free(line);
    return 0;
}
