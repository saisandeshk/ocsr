#include "front-end.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* The values of the bindings around a place in the tree, the newest first. */
struct values {
    unsigned value;
    const struct values *outer;
};

static bool calculate(char op, unsigned a, unsigned b, unsigned *result)
{
    if (op == '/' && b == 0) {
        return false;
    }
    /* unsigned has at least 32 bits here, enough for 65535 * 65535 */
    *result = (op == '+' ? a + b : op == '-' ? a - b : op == '*' ? a * b : a / b) & 0xFFFF;
    return true;
}

static bool evaluate(const struct node *n, const struct values *values, unsigned *result, size_t *error_at)
{
    unsigned first, second;
    if (n->kind == CONSTANT) {
        *result = n->value;
        return true;
    }
    if (n->kind == USE) {
        for (size_t i = 0; i < n->distance; i++) {
            values = values->outer;
        }
        *result = values->value;
        return true;
    }
    if (!evaluate(n->child[0], values, &first, error_at)) {
        return false;
    }
    if (n->kind == BINDING) {
        struct values inside = { .value = first, .outer = values };
        return evaluate(n->child[1], &inside, result, error_at);
    }
    if (n->kind == CONDITIONAL) {
        return evaluate(n->child[first == 0 ? 1 : 2], values, result, error_at);
    }
    if (!evaluate(n->child[1], values, &second, error_at)) {
        return false;
    }
    if (!calculate(n->op, first, second, result)) {
        *error_at = n->start;
        return false;
    }
    return true;
}

enum op { PUSH, ADD, SUB, MUL, DIV, BIND, GET, UNBIND, JZ, JMP, RET };

struct instruction {
    enum op op;
    size_t operand; /* of PUSH, GET, JZ and JMP */
    size_t at;      /* where it comes from in the line */
};

struct program {
    struct instruction code[MAX_LINE + 2]; /* each token becomes one instruction at most, and RET */
    size_t count;
};

static size_t add(struct program *p, enum op op, size_t operand, size_t at)
{
    p->code[p->count] = (struct instruction){ op, operand, at };
    return p->count++;
}

static enum op op_of(char c)
{
    return c == '+' ? ADD : c == '-' ? SUB : c == '*' ? MUL : DIV;
}

/* Whatever the tree is, its code leaves one more value and the bindings as they were. */
static void emit(struct program *p, const struct node *n)
{
    switch (n->kind) {
    case CONSTANT:
        add(p, PUSH, n->value, n->start);
        break;
    case USE:
        add(p, GET, n->distance, n->start);
        break;
    case BINARY:
        emit(p, n->child[0]);
        emit(p, n->child[1]);
        add(p, op_of(n->op), 0, n->start);
        break;
    case BINDING:
        emit(p, n->child[0]);
        add(p, BIND, 0, n->start);
        emit(p, n->child[1]);
        add(p, UNBIND, 0, n->start);
        break;
    case CONDITIONAL: {
        emit(p, n->child[0]);
        size_t to_zero_arm = add(p, JZ, 0, n->start);
        emit(p, n->child[2]);
        size_t to_end = add(p, JMP, 0, n->start);
        p->code[to_zero_arm].operand = p->count;
        emit(p, n->child[1]);
        p->code[to_end].operand = p->count;
        break;
    }
    }
}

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
        if (op != JMP && !arrive(states, count, i, i + 1, d)) {
            return false;
        }
    }
    return count > 0;
}

/* Runs a verified program: nothing has to be checked again but the divisor. */
static bool execute(const struct program *p, unsigned *result, size_t *error_at, struct depths *used)
{
    static unsigned values[MAX_LINE + 2], bindings[MAX_LINE + 2];
    struct depths d = { 0, 0 };
    *used = d;
    for (size_t next = 0;;) {
        const struct instruction *c = &p->code[next++];
        if (c->op >= ADD && c->op <= DIV) {
            unsigned right = values[--d.values], left = values[--d.values];
            if (c->op == DIV && right == 0) {
                *error_at = (size_t)(c - p->code);
                return false;
            }
            unsigned x = c->op == ADD ? left + right : c->op == SUB ? left - right : c->op == MUL ? left * right : left / right;
            values[d.values++] = x & 0xFFFF;
        } else if (c->op == PUSH) {
            values[d.values++] = (unsigned)c->operand;
        } else if (c->op == GET) {
            values[d.values++] = bindings[d.bindings - 1 - c->operand];
        } else if (c->op == BIND) {
            bindings[d.bindings++] = values[--d.values];
        } else if (c->op == UNBIND) {
            d.bindings--;
        } else if (c->op == JMP || (c->op == JZ && values[--d.values] == 0)) {
            next = c->operand;
        } else if (c->op == RET) {
            *result = values[0];
            return true;
        }
        used->values = d.values > used->values ? d.values : used->values;
        used->bindings = d.bindings > used->bindings ? d.bindings : used->bindings;
    }
}

static void report(const char *who, bool ok, unsigned value, size_t error_at)
{
    if (ok) {
        printf("%s %u\n", who, value);
    } else {
        printf("%s evaluate %zu\n", who, error_at);
    }
}

static void compare(const char *line)
{
    static struct program p;
    struct failure f;
    const struct node *root = front_end(line, &f);
    if (root == NULL) {
        printf("%s %zu\n", f.phase, f.at);
        return;
    }
    p.count = 0;
    emit(&p, root);
    add(&p, RET, 0, 0);
    struct depths predicted, used;
    if (!verify(p.code, p.count, &predicted)) {
        fprintf(stderr, "The compiler made a program that is not valid: %s\n", line);
        exit(1);
    }
    unsigned value = 0;
    size_t error_at = 0;
    bool ok = evaluate(root, NULL, &value, &error_at);
    report("tree", ok, value, error_at);
    ok = execute(&p, &value, &error_at, &used);
    report("vm", ok, value, error_at);
    printf("predicted %zu %zu\nused %zu %zu\n", predicted.values, predicted.bindings, used.values, used.bindings);
}

int main(void)
{
    char line[MAX_LINE + 2];
    while (read_line(line)) {
        compare(line);
    }
    return 0;
}
