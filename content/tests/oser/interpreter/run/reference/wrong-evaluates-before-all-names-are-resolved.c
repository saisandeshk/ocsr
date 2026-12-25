#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* The limits: longer lines end the program, deeper trees are an error of the parser. */
enum { MAX_LINE = 4000, MAX_DEPTH = 1000 };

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

struct parser {
    const struct token *next;
    struct node *nodes; /* one per token is enough */
    size_t used, open;
};

/* All of these return NULL when p->next is a token that does not fit, or the tree gets too deep. */
static struct node *expr(struct parser *p);

static bool accept(struct parser *p, int kind)
{
    if (p->next->kind != kind) {
        return false;
    }
    p->next++;
    return true;
}

static struct node *add(struct parser *p, struct node n)
{
    n.depth = 1;
    for (int i = 0; i < 3 && n.child[i] != NULL; i++) {
        if (n.child[i]->depth >= n.depth) {
            n.depth = n.child[i]->depth + 1;
        }
    }
    if (n.depth > MAX_DEPTH) {
        return NULL;
    }
    p->nodes[p->used] = n;
    return &p->nodes[p->used++];
}

static struct node *conditional(struct parser *p)
{
    struct node n = { .kind = CONDITIONAL, .start = p->next[-1].start, .end = p->next[-1].end };
    for (int i = 0; i < 3; i++) {
        if (!accept(p, i == 0 ? '(' : ',') || (n.child[i] = expr(p)) == NULL) {
            return NULL;
        }
    }
    return accept(p, ')') ? add(p, n) : NULL;
}

static struct node *primary(struct parser *p)
{
    const struct token *t = p->next;
    if (accept(p, NUMBER)) {
        return add(p, (struct node){ .kind = CONSTANT, .value = t->value, .start = t->start, .end = t->end });
    }
    if (accept(p, NAME)) {
        return add(p, (struct node){ .kind = USE, .start = t->start, .end = t->end });
    }
    if (accept(p, '(')) {
        struct node *inside = expr(p);
        return inside != NULL && accept(p, ')') ? inside : NULL;
    }
    return accept(p, IFZ) ? conditional(p) : NULL;
}

/* One level of operators, grouped to the left. */
static struct node *chain(struct parser *p, struct node *(*operand)(struct parser *), const char *operators)
{
    struct node *left = operand(p);
    while (left != NULL && (p->next->kind == operators[0] || p->next->kind == operators[1])) {
        const struct token *t = p->next++;
        struct node *right = operand(p);
        if (right == NULL) {
            return NULL;
        }
        left = add(p, (struct node){ .kind = BINARY, .op = (char)t->kind, .start = t->start, .end = t->end, .child = { left, right } });
    }
    return left;
}

static struct node *product(struct parser *p)
{
    return chain(p, primary, "*/");
}

static struct node *binding(struct parser *p)
{
    const struct token *name = p->next;
    struct node n = { .kind = BINDING, .start = name->start, .end = name->end };
    if (!accept(p, NAME) || !accept(p, '=') || (n.child[0] = expr(p)) == NULL) {
        return NULL;
    }
    return accept(p, IN) && (n.child[1] = expr(p)) != NULL ? add(p, n) : NULL;
}

static struct node *expr(struct parser *p)
{
    if (p->open == MAX_DEPTH) {
        return NULL;
    }
    p->open++;
    struct node *n = accept(p, LET) ? binding(p) : chain(p, product, "+-");
    p->open--;
    return n;
}

/* The tree of a whole line, in nodes. */
static struct node *parse(const struct token *tokens, struct node *nodes, size_t *error_at)
{
    struct parser p = { .next = tokens, .nodes = nodes };
    struct node *root = expr(&p);
    if (root == NULL || p.next->kind != END) {
        *error_at = p.next->start;
        return NULL;
    }
    return root;
}

/* The bindings around a place in the tree, the newest first. */
struct scope {
    const struct node *binding;
    const struct scope *outer;
};

/* Gives each use its distance. Stops at the first name without a binding. */
static bool resolve(const char *line, struct node *n, const struct scope *scope, size_t *error_at)
{
    if (n->kind == USE) {
        size_t length = n->end - n->start;
        n->distance = 0;
        for (; scope != NULL; scope = scope->outer, n->distance++) {
            const struct node *b = scope->binding;
            if (b->end - b->start == length && memcmp(line + b->start, line + n->start, length) == 0) {
                return true;
            }
        }
        *error_at = n->start;
        return false;
    }
    /* A name is bound in the body only, which is the second child. */
    struct scope inside = { .binding = n, .outer = scope };
    for (int i = 0; i < 3 && n->child[i] != NULL; i++) {
        if (!resolve(line, n->child[i], n->kind == BINDING && i == 1 ? &inside : scope, error_at)) {
            return false;
        }
    }
    return true;
}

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

static void run(const char *line)
{
    /* The same storage for every line: each phase writes all that the next one reads. */
    static struct token tokens[MAX_LINE + 1];
    static struct node nodes[MAX_LINE + 1];
    struct node *root;
    unsigned value;
    size_t error_at;
    if (!scan(line, tokens, &error_at)) {
        printf("scan %zu\n", error_at);
    } else if ((root = parse(tokens, nodes, &error_at)) == NULL) {
        printf("parse %zu\n", error_at);
    } else if (root->kind == CONDITIONAL && root->child[0]->kind == CONSTANT) {
        root = root->child[root->child[0]->value == 0 ? 1 : 2];
        if (!resolve(line, root, NULL, &error_at)) {
            printf("resolve %zu\n", error_at);
        } else if (!evaluate(root, NULL, &value, &error_at)) {
            printf("evaluate %zu\n", error_at);
        } else {
            printf("%u\n", value);
        }
    } else if (!resolve(line, root, NULL, &error_at)) {
        printf("resolve %zu\n", error_at);
    } else if (!evaluate(root, NULL, &value, &error_at)) {
        printf("evaluate %zu\n", error_at);
    } else {
        printf("%u\n", value);
    }
}

int main(void)
{
    char line[MAX_LINE + 2];
    while (read_line(line)) {
        run(line);
    }
    return 0;
}
