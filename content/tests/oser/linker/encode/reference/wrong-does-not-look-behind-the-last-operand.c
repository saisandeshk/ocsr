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

/* Makes a word of an instruction. Returns NULL, or what is wrong with `*bad`. */
static const char *encode(char *tokens[], unsigned count, uint16_t *word, const char **bad)
{
    *bad = tokens[0];
    const struct operation *o = operations, *end = operations + sizeof operations / sizeof *operations;
    while (o < end && strcmp(o->name, tokens[0]) != 0)
        o++;
    if (o == end)
        return "not an operation";
    if (count - 1 < strlen(o->operands))
        return "the wrong number of operands";

    unsigned x = 0, y = 0, n = 0;
    for (unsigned i = 1; i <= strlen(o->operands); i++) {
        *bad = tokens[i];
        if (o->operands[i - 1] == 'n') {
            if (!parse_byte(tokens[i], &n))
                return "not a number from 0 to 255";
        } else if (!parse_register(tokens[i], i == 1 ? &x : &y)) {
            return "not a register";
        }
    }
    *word = (uint16_t)(o->code << 12 | x << 10 | y << 8 | n);
    return NULL;
}

/* One instruction from standard input. */
static int answer(void)
{
    char line[256], *tokens[4];
    const char *bad;
    uint16_t word;
    unsigned count = fgets(line, sizeof line, stdin) ? split(line, tokens) : 0;
    if (count > 0 && !encode(tokens, count, &word, &bad))
        printf("%04x\n", word);
    else
        printf("error\n");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 1)
        return answer();
    FILE *in = fopen(argv[1], "r");
    if (!in) {
        perror(argv[1]);
        return 1;
    }
    /* Words are only printed when all of them are there. */
    uint16_t *words = NULL;
    size_t count = 0, room = 0, size = 0;
    char *line = NULL;
    for (unsigned number = 1; getline(&line, &size, in) >= 0; number++) {
        char *tokens[4];
        unsigned n = split(line, tokens);
        if (n == 0)
            continue;
        if (count == room && !(words = realloc(words, (room = 2 * room + 64) * sizeof *words))) {
            perror("encode");
            return 1;
        }
        const char *bad, *why = encode(tokens, n, &words[count++], &bad);
        if (why)
            fail(argv[1], number, why, bad);
    }
    for (size_t i = 0; i < count; i++)
        printf(i ? " %04x" : "%04x", words[i]);
    putchar('\n');
    free(words);
    free(line);
    fclose(in);
    return 0;
}
