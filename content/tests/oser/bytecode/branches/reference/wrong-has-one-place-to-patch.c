#include "front-end.h"

#include <stdio.h>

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

static size_t to_zero_arm, to_end;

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
        to_zero_arm = add(p, JZ, 0, n->start);
        emit(p, n->child[2]);
        to_end = add(p, JMP, 0, n->start);
        p->code[to_zero_arm].operand = p->count;
        emit(p, n->child[1]);
        p->code[to_end].operand = p->count;
        break;
    }
    }
}

static void print(const struct program *p)
{
    static const char *const names[] = { "PUSH", "ADD", "SUB", "MUL", "DIV", "BIND", "GET", "UNBIND", "JZ", "JMP", "RET" };
    for (size_t i = 0; i < p->count; i++) {
        const struct instruction *c = &p->code[i];
        printf("%zu %s", i, names[c->op]);
        if (c->op == PUSH || c->op == GET || c->op == JZ || c->op == JMP) {
            printf(" %zu", c->operand);
        }
        putchar('\n');
    }
}

int main(void)
{
    static struct program p;
    char line[MAX_LINE + 2];
    struct failure f;
    if (!read_line(line)) {
        return 0;
    }
    const struct node *root = front_end(line, &f);
    if (root == NULL) {
        printf("%s %zu\n", f.phase, f.at);
        return 0;
    }
    emit(&p, root);
    add(&p, RET, 0, 0);
    print(&p);
    return 0;
}
