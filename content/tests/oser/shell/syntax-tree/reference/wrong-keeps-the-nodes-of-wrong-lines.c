#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define BLANKS " \t\n"
#define MOST 1024 /* words in a line, and so nodes in a tree */

/* A command when left is NONE, otherwise an operator between two smaller trees. */
struct node {
    const char *word;
    int left, right;
};
enum { NONE = -1 };

/* All nodes of one line. Emptying it releases every tree and half-built tree at once. */
struct plan {
    struct node nodes[MOST];
    int count;
};

static int is_operator(const char *word)
{
    return strcmp(word, "|") == 0 || strcmp(word, "&&") == 0;
}

/* Builds the tree of a line, whose words must outlive it. Returns NULL with the root in *root
   (NONE for an empty line), or what is wrong. */
static const char *build(struct plan *p, char *line, int *root)
{
    int stack[MOST], height = 0, first = p->count;
    *root = NONE;
    for (char *w = strtok(line, BLANKS); w; w = strtok(NULL, BLANKS)) {
        struct node n = { w, NONE, NONE };
        if (p->count == MOST)
            return "too many words";
        if (is_operator(w)) {
            if (height < 2)
                return "an operator needs two operands";
            n.right = stack[--height]; /* the one that came last */
            n.left = stack[--height];
        }
        p->nodes[p->count] = n;
        stack[height++] = p->count++;
    }
    if (height > 1)
        return "operands are left over";
    if (height == 1)
        *root = stack[0];
    p->count = first;
    return NULL;
}

static void print(const struct plan *p, int at)
{
    const struct node *n = &p->nodes[at];
    if (n->left == NONE) {
        fputs(n->word, stdout);
        return;
    }
    putchar('(');
    print(p, n->left);
    printf(" %s ", n->word);
    print(p, n->right);
    putchar(')');
}

int main(void)
{
    static struct plan plan;
    char *line = NULL;
    size_t room = 0;
    while (getline(&line, &room, stdin) > 0) {
        int root;
        const char *wrong = build(&plan, line, &root);
        if (wrong) {
            fprintf(stderr, "%s\n", wrong);
            puts("error");
        } else if (root != NONE) {
            print(&plan, root);
            putchar('\n');
        }
    }
    free(line);
    return 0;
}
