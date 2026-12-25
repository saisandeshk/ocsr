/* The scanner, the parser and the resolver of the interpreter project behind one function. */
#ifndef FRONT_END_H
#define FRONT_END_H
#include <stdbool.h>
#include <stddef.h>

enum { MAX_LINE = 4000, MAX_DEPTH = 1000 };

enum node_kind { CONSTANT, USE, BINARY, BINDING, CONDITIONAL };

struct node {
    enum node_kind kind;
    char op;                 /* of a BINARY */
    unsigned value;          /* of a CONSTANT */
    size_t start, end;       /* its name, number or operator in the line */
    size_t distance;         /* of a USE: how many newer bindings there are */
    size_t depth;            /* levels of this tree */
    struct node *child[3];   /* in the order in which they are written */
};

struct failure {
    const char *phase;
    size_t at;
};

/* The resolved tree of a line, there until the next call. NULL when a phase fails. */
const struct node *front_end(const char *line, struct failure *f);

/* Reads a line without its end into MAX_LINE + 2 bytes. False when there is none left. */
bool read_line(char *line);

#endif
