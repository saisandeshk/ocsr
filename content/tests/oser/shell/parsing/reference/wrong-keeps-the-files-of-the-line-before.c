#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define BLANKS " \t\n"
#define OPERATORS "<>|&"
#define MOST_WORDS 128
#define MOST_COMMANDS 64

/* A part of the line, which has to outlive it. */
struct view {
    const char *text;
    int length;
};

struct token {
    enum { WORD, OPERATOR, END } kind;
    union {
        struct view word; /* WORD */
        char symbol;      /* OPERATOR */
    };
};

struct command {
    struct view words[MOST_WORDS];
    int count;
    struct view input, output; /* text is NULL when there is none */
};

struct pipeline {
    struct command commands[MOST_COMMANDS];
    int count;
    bool background;
};

/* The token at *at, which moves behind it. */
static struct token next(const char **at)
{
    struct token t = { .kind = END };
    const char *s = *at + strspn(*at, BLANKS);
    if (*s && strchr(OPERATORS, *s)) {
        t.kind = OPERATOR;
        t.symbol = *s++;
    } else if (*s) {
        t.kind = WORD;
        t.word = (struct view){ s, (int)strcspn(s, BLANKS OPERATORS) };
        s += t.word.length;
    }
    *at = s;
    return t;
}

/* Fills in the pipeline. Returns NULL, or what is wrong with the line. */
static const char *parse(const char *line, struct pipeline *p)
{
    p->count = 0;
    p->background = false;
    for (int i = 0; i < MOST_COMMANDS; i++)
        p->commands[i].count = 0;
    struct token t = next(&line);
    if (t.kind == END)
        return NULL;
    struct command *c = &p->commands[p->count++];
    for (;; t = next(&line)) {
        if (t.kind == WORD) {
            if (c->count == MOST_WORDS)
                return "too many words";
            c->words[c->count++] = t.word;
        } else if (t.kind == OPERATOR && (t.symbol == '<' || t.symbol == '>')) {
            struct token file = next(&line);
            if (file.kind != WORD)
                return "a redirection needs a file name";
            *(t.symbol == '<' ? &c->input : &c->output) = file.word;
        } else {
            /* A pipe, an ampersand and the end of the line all finish a command. */
            if (c->count == 0)
                return "a command is missing";
            if (t.kind == END)
                return NULL;
            if (t.symbol == '&') {
                p->background = true;
                return next(&line).kind == END ? NULL : "nothing can follow &";
            }
            if (p->count == MOST_COMMANDS)
                return "too many commands";
            c = &p->commands[p->count++];
        }
    }
}

static void print_part(const char *what, struct view v)
{
    if (v.text)
        printf("%s %.*s\n", what, v.length, v.text);
}

static void print(const struct pipeline *p)
{
    for (int i = 0; i < p->count; i++) {
        const struct command *c = &p->commands[i];
        print_part("command", c->words[0]);
        for (int k = 1; k < c->count; k++)
            print_part("  argument", c->words[k]);
        print_part("  input", c->input);
        print_part("  output", c->output);
    }
    if (p->count)
        puts(p->background ? "background" : "foreground");
}

int main(void)
{
    static struct pipeline p;
    char *line = NULL;
    size_t room = 0;
    while (getline(&line, &room, stdin) > 0) {
        const char *wrong = parse(line, &p);
        if (wrong) {
            fprintf(stderr, "%s\n", wrong);
            puts("error");
        } else {
            print(&p);
        }
    }
    free(line);
    return 0;
}
