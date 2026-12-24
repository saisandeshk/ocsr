#include <stdio.h>
#include <stdlib.h>

typedef struct tree {
    int key;
    struct tree *left, *right;
} tree;

static tree *insert(tree *t, int key)
{
    if (!t) {
        tree *n = calloc(1, sizeof *n);
        n->key = key;
        return n;
    }
    if (key < t->key)
        t->left = insert(t->left, key);
    else if (key > t->key)
        t->right = insert(t->right, key);
    return t;
}

static tree *rotate_right(tree *y)
{
    tree *x = y->left;
    y->left = x->right;
    x->right = y;
    return x;
}

static void walk(const tree *t)
{
    if (!t) return;
    walk(t->left);
    printf("%d ", t->key);
    walk(t->right);
}

int main(void)
{
    int keys[] = { 50, 30, 70, 20, 40, 60, 80, 10 };
    tree *root = NULL;
    for (int i = 0; i < 8; i++)
        root = insert(root, keys[i]);
    root = rotate_right(root);
    walk(root);
    puts("");
    return 0;
}
