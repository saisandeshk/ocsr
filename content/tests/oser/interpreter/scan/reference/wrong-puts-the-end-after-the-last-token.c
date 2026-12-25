#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { MAX_LINE = 4000 };

/* A symbol is its own kind: '+' is a plus. */
enum { END = 256, NUMBER, NAME, LET, IN, IFZ };

struct token {
    int kind;
    unsigned value;    /* of a NUMBER */
    size_t start, end; /* where it is in the line */
};

static int kind_of_word(const char *word, size_t length)
{
    static const struct {
        const char *word;
        int kind;
    } reserved[] = { { "let", LET }, { "in", IN }, { "ifz", IFZ } };
    for (size_t i = 0; i < sizeof reserved / sizeof *reserved; i++) {
        if (strlen(reserved[i].word) == length && memcmp(reserved[i].word, word, length) == 0) {
            return reserved[i].kind;
        }
    }
    return NAME;
}

static bool is_letter(char c)
{
    return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z');
}

static bool is_digit(char c)
{
    return c >= '0' && c <= '9';
}

/* Writes the tokens of a line and an END: at most one per byte and one more. */
static bool scan(const char *line, struct token *to, size_t *error_at)
{
    size_t i = 0;
    for (;;) {
        while (line[i] == ' ' || (line[i] >= '\t' && line[i] <= '\r')) {
            i++;
        }
        struct token t = { .start = i };
        if (line[i] == '\0') {
            while (i > 0 && line[i - 1] == ' ') {
                i--;
            }
            t.start = i;
            t.kind = END;
        } else if (is_letter(line[i])) {
            while (is_letter(line[i]) || is_digit(line[i])) {
                i++;
            }
            t.kind = kind_of_word(line + t.start, i - t.start);
        } else if (is_digit(line[i])) {
            t.kind = NUMBER;
            for (; is_digit(line[i]); i++) {
                t.value = 10 * t.value + (unsigned)(line[i] - '0');
                if (t.value > 65535) {
                    *error_at = t.start;
                    return false;
                }
            }
        } else if (strchr("+-*/()=,", line[i]) != NULL) {
            t.kind = line[i++];
        } else {
            *error_at = i;
            return false;
        }
        t.end = i;
        *to++ = t;
        if (t.kind == END) {
            return true;
        }
    }
}

/* Reads a line without its end. False when there is none left. */
static bool read_line(char *line)
{
    if (fgets(line, MAX_LINE + 2, stdin) == NULL) {
        return false;
    }
    size_t length = strcspn(line, "\n");
    if (length > MAX_LINE) {
        fprintf(stderr, "A line is longer than %d bytes.\n", MAX_LINE);
        exit(1);
    }
    line[length] = '\0';
    return true;
}

static void show(const struct token *t)
{
    static const char *const names[] = { "end", "number", "name", "let", "in", "ifz" };
    if (t->kind < END) {
        printf("%c", t->kind);
    } else {
        fputs(names[t->kind - END], stdout);
    }
    printf(" [%zu,%zu)\n", t->start, t->end);
}

int main(void)
{
    char line[MAX_LINE + 2];
    struct token tokens[MAX_LINE + 1];
    size_t error_at;
    if (!read_line(line)) {
        return 0;
    }
    if (!scan(line, tokens, &error_at)) {
        printf("scan %zu\n", error_at);
        return 0;
    }
    const struct token *t = tokens;
    do {
        show(t);
    } while (t++->kind != END);
    return 0;
}
