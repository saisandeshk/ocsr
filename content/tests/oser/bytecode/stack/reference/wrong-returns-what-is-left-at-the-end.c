#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { CAPACITY = 64 };

/* Runs a program of words. NULL when it returns a number, or else what went wrong. */
static const char *run(char *line, unsigned *result)
{
    unsigned stack[CAPACITY];
    size_t depth = 0, at = 0;
    for (char *op = strtok(line, " \n"); op != NULL; op = strtok(NULL, " \n"), at++) {
        bool is_number = op[0] >= '0' && op[0] <= '9', is_ret = strcmp(op, "RET") == 0;
        if (is_number) {
            if (depth == CAPACITY) {
                return "the stack is full";
            }
            stack[depth++] = (unsigned)strtoul(op, NULL, 10) & 0xFFFF;
        } else if (is_ret) {
            *result = stack[0];
            return depth == 1 ? NULL : depth == 0 ? "nothing to return" : "more than one value is left";
        } else {
            if (depth < 2) {
                return "a value is missing";
            }
            unsigned right = stack[depth - 1], left = stack[depth - 2], x;
            if (strcmp(op, "ADD") == 0) {
                x = left + right;
            } else if (strcmp(op, "SUB") == 0) {
                x = left - right;
            } else if (strcmp(op, "MUL") == 0) {
                x = left * right;
            } else if (strcmp(op, "DIV") != 0) {
                return "an unknown instruction";
            } else if (right == 0) {
                return "division by zero";
            } else {
                x = left / right;
            }
            stack[depth-- - 2] = x & 0xFFFF;
        }
        fprintf(stderr, "%zu %s:", at, op);
        for (size_t i = 0; i < depth; i++) {
            fprintf(stderr, " %u", stack[i]);
        }
        fputc('\n', stderr);
    }
    if (depth == 1) {
        *result = stack[0];
        return NULL;
    }
    return "RET is missing";
}

int main(void)
{
    static char line[100000];
    unsigned result;
    const char *error = run(fgets(line, sizeof line, stdin) == NULL ? strcpy(line, "") : line, &result);
    if (error == NULL) {
        printf("%u\n", result);
    } else {
        fprintf(stderr, "%s\n", error);
        puts("error");
    }
    return 0;
}
