The tests look into the tree, so its nodes have to look like this. More fields can follow after these.

```c
struct node {
    uint32_t start, end; /* pages. The end is not a part of it */
    struct node *left, *right;
    bool red;
};

/* Adds a region. False when it is empty, overlaps another one, or
   without memory: then the tree is as it was. */
bool plain_insert(struct node **root, uint32_t start, uint32_t end);
bool red_black_insert(struct node **root, uint32_t start, uint32_t end);

/* The region that this page is in, or NULL. */
const struct node *tree_find(const struct node *root, uint32_t page);

/* How many levels it has. An empty tree has none. */
size_t tree_height(const struct node *root);

/* Frees every node. */
void tree_free(struct node *root);
```

- An empty tree is a `NULL`.
- `plain_insert` makes the new node a leaf and changes nothing else. It leaves `red` false.
- After each `red_black_insert` the rules hold: the root is black, no red node has a red child, and every path from the root to a missing child has the same number of black nodes.

The comparison with your sorted array is for you.
