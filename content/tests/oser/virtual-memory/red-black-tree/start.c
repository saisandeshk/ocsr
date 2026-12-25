#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

struct node {
    uint32_t start, end; /* pages. The end is not a part of it */
    struct node *left, *right;
    bool red;
};

/* Adds a region to an ordinary search tree. False when it is empty, overlaps another one,
   or without memory: then the tree is as it was. */
bool plain_insert(struct node **root, uint32_t start, uint32_t end)
{
    (void)root, (void)start, (void)end;
    return false;
}

/* The same, and the tree stays a red-black tree. */
bool red_black_insert(struct node **root, uint32_t start, uint32_t end)
{
    (void)root, (void)start, (void)end;
    return false;
}

/* The region that this page is in, or NULL. */
const struct node *tree_find(const struct node *root, uint32_t page)
{
    (void)root, (void)page;
    return NULL;
}

/* How many levels it has. An empty tree has none. */
size_t tree_height(const struct node *root)
{
    (void)root;
    return 0;
}

/* Frees every node. */
void tree_free(struct node *root)
{
    (void)root;
}

int main(void)
{
    return 0;
}
