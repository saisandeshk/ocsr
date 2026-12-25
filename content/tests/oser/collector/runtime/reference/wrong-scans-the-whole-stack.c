#include <inttypes.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { MAX_SLOTS = 64, MAX_VALUES = 64, MAX_BINDINGS = 64 };
enum tag { NIL, INTEGER, REFERENCE };

struct value {
    enum tag tag;
    int64_t integer;
    uint32_t slot, generation;
};

struct slot {
    struct value first, second;
    uint32_t generation;
    bool used, marked;
};

struct heap {
    size_t capacity;
    struct slot slots[MAX_SLOTS];
};

struct collected {
    size_t live, reclaimed, free;
};

void heap_init(struct heap *h, size_t capacity);
bool pair_new(struct heap *h, struct value first, struct value second, struct value *made);
struct slot *pair_at(struct heap *h, struct value v);
bool collect(struct heap *h, const struct value *roots, size_t count, struct collected *result);

struct machine {
    struct heap heap;
    bool always; /* collect before every pair */
    struct value stack[MAX_VALUES], bindings[MAX_BINDINGS];
    size_t depth, bound;
    size_t used, peak, collections;
};

/* Everything the program can still use: the active part of the stack and of the bindings. */
static size_t collect_now(struct machine *m)
{
    struct value roots[MAX_VALUES + MAX_BINDINGS];
    struct collected c;
    memcpy(roots, m->stack, sizeof m->stack);
    memcpy(roots + MAX_VALUES, m->bindings, m->bound * sizeof *roots);
    for (size_t i = m->depth; i < MAX_VALUES; i++) {
        if (pair_at(&m->heap, roots[i]) == NULL) {
            roots[i].tag = NIL;
        }
    }
    if (!collect(&m->heap, roots, MAX_VALUES + m->bound, &c)) {
        fputs("runtime: a root is not valid\n", stderr);
        exit(3);
    }
    m->collections++;
    m->used = c.live;
    return c.live;
}

static bool push(struct machine *m, struct value v)
{
    if (m->depth == MAX_VALUES) {
        return false;
    }
    m->stack[m->depth++] = v;
    return true;
}

static bool pair(struct machine *m)
{
    if (m->depth < 2) {
        return false;
    }
    /* Both operands stay on the stack until the pair exists, so a collection finds them. */
    if (m->always || m->used == m->heap.capacity) {
        collect_now(m);
    }
    struct value *left = &m->stack[m->depth - 2], made;
    if (!pair_new(&m->heap, left[0], left[1], &made)) {
        return false;
    }
    m->used++;
    if (m->used > m->peak) {
        m->peak = m->used;
    }
    *left = made;
    m->depth--;
    return true;
}

static bool field(struct machine *m, bool second)
{
    const struct slot *s = m->depth > 0 ? pair_at(&m->heap, m->stack[m->depth - 1]) : NULL;
    if (s == NULL) {
        return false;
    }
    m->stack[m->depth - 1] = second ? s->second : s->first;
    return true;
}

static bool step(struct machine *m, const char *op, int64_t n)
{
    if (strcmp(op, "PUSH") == 0) {
        return push(m, (struct value){ .tag = INTEGER, .integer = n });
    }
    if (strcmp(op, "NIL") == 0) {
        return push(m, (struct value){ .tag = NIL });
    }
    if (strcmp(op, "PAIR") == 0) {
        return pair(m);
    }
    if (strcmp(op, "FIRST") == 0 || strcmp(op, "SECOND") == 0) {
        return field(m, op[0] == 'S');
    }
    if (strcmp(op, "DROP") == 0) {
        return m->depth > 0 && m->depth-- > 0;
    }
    if (strcmp(op, "BIND") == 0) {
        if (m->depth == 0 || m->bound == MAX_BINDINGS) {
            return false;
        }
        m->bindings[m->bound++] = m->stack[--m->depth];
        return true;
    }
    if (strcmp(op, "GET") == 0) {
        return n >= 0 && (size_t)n < m->bound && push(m, m->bindings[m->bound - 1 - (size_t)n]);
    }
    if (strcmp(op, "UNBIND") == 0) {
        return m->bound > 0 && m->bound-- > 0;
    }
    if (strcmp(op, "COLLECT") == 0) {
        printf("live %zu\n", collect_now(m));
        return true;
    }
    return false;
}

static void show(struct machine *m, struct value v)
{
    const struct slot *s = pair_at(&m->heap, v);
    if (s != NULL) {
        putchar('(');
        show(m, s->first);
        putchar(',');
        show(m, s->second);
        putchar(')');
    } else if (v.tag == INTEGER) {
        printf("%" PRId64, v.integer);
    } else {
        fputs("nil", stdout);
    }
}

int main(int argc, char **argv)
{
    static struct machine m;
    size_t slots = argc == 3 ? strtoul(argv[2], NULL, 10) : 0;
    if (slots == 0 || slots > MAX_SLOTS) {
        fputs("usage: runtime full|always <slots>\n", stderr);
        return 2;
    }
    heap_init(&m.heap, slots);
    m.always = strcmp(argv[1], "always") == 0;
    char line[100], op[20];
    for (size_t at = 0; fgets(line, sizeof line, stdin) != NULL; at++) {
        int64_t n = 0;
        if (sscanf(line, "%19s %" SCNd64, op, &n) < 1 || !step(&m, op, n)) {
            printf("error at %zu\n", at);
            return 1;
        }
    }
    for (size_t i = 0; i < m.depth; i++) {
        show(&m, m.stack[i]);
        putchar('\n');
    }
    printf("peak %zu\ncollections %zu\n", m.peak, m.collections);
    return 0;
}
