#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

struct node {
    uint32_t start, end;
    struct node *left, *right;
    bool red;
    struct node *parent;
};

/* Puts a new leaf where it belongs. NULL when it is empty, overlaps, or there is no memory. */
static struct node *add_leaf(struct node **root, uint32_t start, uint32_t end)
{
    if (start >= end) {
        return NULL;
    }
    struct node **link = root, *parent = NULL;
    while (*link != NULL) {
        /* Every region that could overlap lies on this path: what is beyond a neighbor is out of reach. */
        parent = *link;
        if (end <= parent->start) {
            link = &parent->left;
        } else if (start >= parent->end) {
            link = &parent->right;
        } else {
            return NULL;
        }
    }
    struct node *n = malloc(sizeof *n);
    if (n != NULL) {
        *n = (struct node){ .start = start, .end = end, .parent = parent };
        *link = n;
    }
    return n;
}

bool plain_insert(struct node **root, uint32_t start, uint32_t end)
{
    return add_leaf(root, start, end) != NULL;
}

/* The child takes the place of its parent, which goes down on the other side. */
static void rotate_up(struct node **root, struct node *child)
{
    struct node *parent = child->parent, *above = parent->parent;
    struct node **link = above == NULL ? root : above->left == parent ? &above->left : &above->right;
    struct node *moving;
    if (parent->left == child) {
        moving = child->right;
        child->right = parent;
        parent->left = moving;
    } else {
        moving = child->left;
        child->left = parent;
        parent->right = moving;
    }
    if (moving != NULL) {
        moving->parent = parent;
    }
    parent->parent = child;
    child->parent = above;
    *link = child;
}

bool red_black_insert(struct node **root, uint32_t start, uint32_t end)
{
    struct node *n = add_leaf(root, start, end);
    if (n == NULL) {
        return false;
    }
    n->red = true;
    /* The only rule that can be broken is that n and its parent are both red. */
    while (n->parent != NULL && n->parent->red) {
        struct node *parent = n->parent, *above = parent->parent; /* it exists: the root is black */
        if (above == NULL) {
            break;
        }
        struct node *uncle = above->left == parent ? above->right : above->left;
        if (uncle != NULL && uncle->red) {
            parent->red = uncle->red = false;
            above->red = true;
            n = above;
            continue;
        }
        if ((above->left == parent) != (parent->left == n)) {
            rotate_up(root, n); /* now all three lean to the same side */
            parent = n;
        }
        rotate_up(root, parent);
        parent->red = false;
        above->red = true;
        break;
    }
    return true;
}

const struct node *tree_find(const struct node *root, uint32_t page)
{
    while (root != NULL && (page < root->start || page >= root->end)) {
        root = page < root->start ? root->left : root->right;
    }
    return root;
}

size_t tree_height(const struct node *root)
{
    if (root == NULL) {
        return 0;
    }
    size_t left = tree_height(root->left), right = tree_height(root->right);
    return 1 + (left > right ? left : right);
}

void tree_free(struct node *root)
{
    if (root != NULL) {
        tree_free(root->left);
        tree_free(root->right);
        free(root);
    }
}

int main(void)
{
    struct node *plain = NULL, *balanced = NULL;
    for (uint32_t start = 10; start <= 30; start += 10) {
        if (!plain_insert(&plain, start, start + 4) || !red_black_insert(&balanced, start, start + 4)) {
            return 1;
        }
    }
    bool ok = tree_height(plain) == 3 && tree_height(balanced) == 2;
    tree_free(plain);
    tree_free(balanced);
    return ok ? 0 : 1;
}
