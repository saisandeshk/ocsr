#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>

enum { MAX_LINE = 4000 }; /* a program has at most 2 instructions more */

enum op { PUSH, ADD, SUB, MUL, DIV, BIND, GET, UNBIND, JZ, JMP, RET };

struct instruction {
    enum op op;
    size_t operand; /* of PUSH, GET, JZ and JMP */
};

struct depths {
    size_t values, bindings;
};

/* What is known about an instruction before it runs. */
struct state {
    bool reached;
    struct depths depths;
};

/* One way to get from one instruction to another. All ways have to come with the same depths. */
static bool arrive(struct state *states, size_t count, size_t from, size_t to, struct depths d)
{
    if (to <= from || to >= count) {
        return false;
    }
    struct state *s = &states[to];
    if (s->reached) {
        return s->depths.values == d.values && s->depths.bindings == d.bindings;
    }
    *s = (struct state){ .reached = true, .depths = d };
    return true;
}

/* All jumps go forward, so when it is an instruction's turn, every way to it has been seen. */
static bool verify(const struct instruction *code, size_t count, struct depths *most)
{
    static const struct {
        size_t takes, leaves; /* values */
    } ops[] = { [PUSH] = { 0, 1 }, [ADD] = { 2, 1 }, [SUB] = { 2, 1 }, [MUL] = { 2, 1 }, [DIV] = { 2, 1 }, [BIND] = { 1, 0 },
        [GET] = { 0, 1 }, [UNBIND] = { 0, 0 }, [JZ] = { 1, 0 }, [JMP] = { 0, 0 }, [RET] = { 1, 1 } };
    static struct state states[MAX_LINE + 2];
    memset(states, 0, sizeof states);
    states[0].reached = true;
    *most = (struct depths){ 0, 0 };
    for (size_t i = 0; i < count; i++) {
        enum op op = code[i].op;
        struct depths d = states[i].depths;
        if (!states[i].reached || d.values < ops[op].takes) {
            return false;
        }
        if ((op == GET && code[i].operand >= d.bindings) || (op == UNBIND && d.bindings == 0)) {
            return false;
        }
        d.values = d.values - ops[op].takes + ops[op].leaves;
        d.bindings = op == BIND ? d.bindings + 1 : op == UNBIND ? d.bindings - 1 : d.bindings;
        most->values = d.values > most->values ? d.values : most->values;
        most->bindings = d.bindings > most->bindings ? d.bindings : most->bindings;
        if (op == RET) {
            if (d.values != 1 || d.bindings != 0) {
                return false;
            }
            continue;
        }
        if ((op == JZ || op == JMP) && !arrive(states, count, i, code[i].operand, d)) {
            return false;
        }
        if (op == JZ && i > 0 && code[i - 1].op == PUSH && code[i - 1].operand == 0) {
            i = code[i].operand - 1; /* the test is zero */
            continue;
        }
        if (op != JMP && !arrive(states, count, i, i + 1, d)) {
            return false;
        }
    }
    return count > 0;
}

/* Reads one line. False when it is no instruction. */
static bool read(const char *line, struct instruction *c)
{
    static const char *const names[] = { "PUSH", "ADD", "SUB", "MUL", "DIV", "BIND", "GET", "UNBIND", "JZ", "JMP", "RET" };
    char name[8], digits[8], rest;
    int words = sscanf(line, "%7s %7[0-9]%c", name, digits, &rest);
    size_t length = words >= 1 ? strlen(name) : 0;
    for (size_t i = 0; i < sizeof names / sizeof *names; i++) {
        if (words >= 1 && strcmp(names[i], name) == 0) {
            c->op = (enum op)i;
            if (c->op == PUSH || c->op == GET || c->op == JZ || c->op == JMP) {
                return words == 3 && rest == '\n' && sscanf(digits, "%zu", &c->operand) == 1 && c->operand <= 65535;
            }
            return strcmp(line + length, "\n") == 0;
        }
    }
    return false;
}

int main(void)
{
    static struct instruction code[MAX_LINE + 2];
    char line[100];
    size_t count = 0;
    struct depths most;
    bool ok = true;
    while (ok && fgets(line, sizeof line, stdin) != NULL) {
        ok = count < MAX_LINE + 2 && read(line, &code[count]);
        count++;
    }
    if (ok && verify(code, count, &most)) {
        printf("accepted %zu %zu\n", most.values, most.bindings);
    } else {
        puts("rejected");
    }
    return 0;
}
