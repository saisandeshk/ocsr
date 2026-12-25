#include "check.h"
#include "heap.h"

struct node { uint32_t start, end; struct node *left, *right; bool red; };
typedef bool inserting(struct node **root, uint32_t start, uint32_t end);
inserting plain_insert, red_black_insert;
const struct node *tree_find(const struct node *root, uint32_t page);
size_t tree_height(const struct node *root);
void tree_free(struct node *root);

/* How many regions there are. They have to be in order: "low" is where the last one ended. */
static size_t in_order(const struct node *n, uint32_t *low)
{
    if (n == NULL) return 0;
    size_t left = in_order(n->left, low);
    bool the_regions_are_in_order = n->start >= *low && n->end > n->start;
    CHECK(the_regions_are_in_order);
    *low = n->end;
    return left + 1 + in_order(n->right, low);
}
/* The number of black nodes on each path down. */
static size_t blacks(const struct node *n)
{
    if (n == NULL) return 0;
    bool a_red_node_has_a_red_child = n->red && ((n->left && n->left->red) || (n->right && n->right->red));
    CHECK(!a_red_node_has_a_red_child);
    size_t blacks_on_the_left = blacks(n->left), blacks_on_the_right = blacks(n->right);
    CHECK_EQ(blacks_on_the_left, blacks_on_the_right);
    return blacks_on_the_left + !n->red;
}
static void keeps_the_rules(const struct node *root, size_t count)
{
    uint32_t low = 0;
    CHECK_EQ(in_order(root, &low), count);
    bool the_root_is_black = root == NULL || !root->red;
    CHECK(the_root_is_black);
    blacks(root);
}
/* Regions of four pages that begin at 10, 20, 30, ... in the order given, checked after each one. */
static struct node *red_black(const uint32_t *order, size_t n)
{
    struct node *root = NULL;
    for (size_t i = 0; i < n; i++) {
        CHECK(red_black_insert(&root, 10 * order[i], 10 * order[i] + 4));
        keeps_the_rules(root, i + 1);
    }
    return root;
}
static uint32_t start_of(const struct node *n) { return n ? n->start : 0; }

TEST(a_plain_tree_puts_smaller_starts_on_the_left)
{
    struct node *root = NULL;
    CHECK(plain_insert(&root, 20, 24) && plain_insert(&root, 10, 14) && plain_insert(&root, 30, 34) && plain_insert(&root, 15, 18));
    CHECK_EQ(start_of(root), 20);
    CHECK_EQ(start_of(root->left), 10);
    CHECK_EQ(start_of(root->right), 30);
    CHECK(root->left != NULL);
    CHECK_EQ(start_of(root->left->right), 15);
    tree_free(root);
}
TEST(a_page_is_found_in_its_region)
{
    struct node *root = NULL;
    CHECK(tree_find(root, 10) == NULL);
    CHECK(plain_insert(&root, 10, 14) && plain_insert(&root, 20, 24) && plain_insert(&root, 30, 34));
    CHECK_EQ(start_of(tree_find(root, 23)), 20);
    CHECK_EQ(start_of(tree_find(root, 20)), 20);
    CHECK(tree_find(root, 24) == NULL); /* a gap */
    CHECK(tree_find(root, 9) == NULL);
    CHECK_EQ(start_of(tree_find(root, 33)), 30);
    CHECK(tree_find(root, 34) == NULL);
    tree_free(root);
}
TEST(the_height_counts_levels)
{
    struct node *root = NULL;
    CHECK_EQ(tree_height(root), 0);
    CHECK(plain_insert(&root, 10, 14));
    CHECK_EQ(tree_height(root), 1);
    CHECK(plain_insert(&root, 20, 24) && plain_insert(&root, 30, 34));
    CHECK_EQ(tree_height(root), 3); /* in ascending order a plain tree is a list */
    CHECK(plain_insert(&root, 5, 8));
    CHECK_EQ(tree_height(root), 3);
    tree_free(root);
}
TEST(a_red_black_tree_of_three_has_two_levels)
{
    struct node *root = red_black((uint32_t[]){ 1, 2, 3 }, 3);
    CHECK_EQ(start_of(root), 20);
    CHECK_EQ(tree_height(root), 2);
    CHECK_EQ(start_of(tree_find(root, 23)), 20);
    CHECK(tree_find(root, 24) == NULL);
    tree_free(root);
}
TEST(all_four_shapes_of_three_nodes_are_balanced)
{
    static const uint32_t orders[][3] = { { 1, 2, 3 }, { 3, 2, 1 }, { 1, 3, 2 }, { 3, 1, 2 } };
    for (int i = 0; i < 4; i++) {
        struct node *root = red_black(orders[i], 3);
        CHECK_EQ(start_of(root), 20);
        CHECK_EQ(tree_height(root), 2);
        tree_free(root);
    }
}
TEST(ascending_and_descending_order_keep_the_rules)
{
    uint32_t up[200], down[200];
    for (uint32_t i = 0; i < 200; i++) up[i] = i + 1, down[i] = 200 - i;
    struct node *a = red_black(up, 200), *b = red_black(down, 200);
    CHECK(tree_height(a) <= 15); /* twice the logarithm of 201 */
    CHECK(tree_height(b) <= 15);
    tree_free(a);
    tree_free(b);
}
TEST(every_order_of_seven_regions_keeps_the_rules)
{
    uint32_t order[7] = { 1, 2, 3, 4, 5, 6, 7 };
    size_t at[7] = { 0 }, i = 0; /* Heap's way through all 5,040 orders */
    tree_free(red_black(order, 7));
    while (i < 7) {
        if (at[i] < i) {
            size_t k = i % 2 ? at[i] : 0;
            uint32_t t = order[k];
            order[k] = order[i], order[i] = t;
            tree_free(red_black(order, 7));
            at[i]++;
            i = 0;
        } else at[i++] = 0;
    }
}
TEST(both_trees_find_the_same)
{
    struct node *plain = NULL, *balanced = NULL;
    uint32_t random = 1;
    size_t count = 0;
    for (int i = 0; i < 1000; i++) {
        random = random * 1103515245 + 12345;
        uint32_t start = (random >> 12) % 5000, end = start + 1 + (random >> 28);
        bool ok = plain_insert(&plain, start, end);
        CHECK_EQ(red_black_insert(&balanced, start, end), ok);
        count += ok;
    }
    CHECK(count > 100);
    keeps_the_rules(balanced, count);
    uint32_t low = 0;
    CHECK_EQ(in_order(plain, &low), count);
    for (uint32_t page = 0; page < 5020; page++) {
        CHECK_EQ(start_of(tree_find(plain, page)), start_of(tree_find(balanced, page)));
        CHECK_EQ(tree_find(plain, page) != NULL, tree_find(balanced, page) != NULL);
    }
    tree_free(plain);
    tree_free(balanced);
}
TEST(an_overlap_or_an_empty_region_changes_nothing)
{
    inserting *both[] = { plain_insert, red_black_insert };
    static const uint32_t bad[][2] = { { 20, 24 }, { 21, 23 }, { 18, 26 }, { 18, 21 }, { 23, 30 }, { 12, 22 }, { 5, 50 }, { 32, 33 }, { 9, 11 }, { 40, 40 }, { 42, 41 } };
    for (int t = 0; t < 2; t++) {
        struct node *root = NULL;
        CHECK(both[t](&root, 20, 24) && both[t](&root, 10, 14) && both[t](&root, 30, 34));
        long held = heap.held;
        for (int i = 0; i < 11; i++) CHECK(!both[t](&root, bad[i][0], bad[i][1]));
        uint32_t low = 0;
        CHECK_EQ(in_order(root, &low), 3);
        CHECK_EQ(heap.held, held);
        CHECK(both[t](&root, 14, 20)); /* to touch is not to overlap */
        CHECK(both[t](&root, 24, 30));
        CHECK_EQ(start_of(tree_find(root, 14)), 14);
        CHECK_EQ(start_of(tree_find(root, 29)), 24);
        tree_free(root);
    }
}
TEST(without_memory_nothing_changes)
{
    struct node *root = red_black((uint32_t[]){ 1, 2, 3, 4 }, 4), *plain = NULL;
    heap.grants = 0;
    CHECK(!red_black_insert(&root, 50, 54));
    CHECK(!plain_insert(&plain, 50, 54));
    heap.grants = -1;
    keeps_the_rules(root, 4);
    CHECK(plain == NULL);
    tree_free(root);
}
TEST(every_node_is_freed)
{
    long held = heap.held;
    struct node *root = NULL;
    for (uint32_t i = 0; i < 1000; i++) CHECK(red_black_insert(&root, 2 * i, 2 * i + 1));
    CHECK(heap.held > held);
    tree_free(root);
    CHECK_EQ(heap.held, held);
    tree_free(NULL);
    heap_check();
}
