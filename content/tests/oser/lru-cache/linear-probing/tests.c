#include "check.h"
#include "heap.h"
#include <limits.h>
/* A search that never ends is the mistake to expect here: a second is long enough to tell. */
#undef TEST
#define TEST(name) TEST_WITHIN(name, 1)

struct probe;
struct probe *probe_new(size_t cells);
bool probe_put(struct probe *p, int key, int slot);
bool probe_find(const struct probe *p, int key, int *slot);
bool probe_delete(struct probe *p, int key);
void probe_free(struct probe *p);

/* The slot a key leads to, -1 when it is not there. */
static int slot_of(const struct probe *p, int key) { int slot = -1; return probe_find(p, key, &slot) ? slot : -1; }

TEST(a_key_leads_to_its_slot)
{
    struct probe *p = probe_new(5);
    CHECK(p != NULL);
    CHECK(probe_put(p, 7, 70)); CHECK(probe_put(p, 3, 30));
    CHECK_EQ(slot_of(p, 7), 70);
    CHECK_EQ(slot_of(p, 3), 30);
    CHECK_EQ(slot_of(p, 8), -1);
    probe_free(p);
}
TEST(zero_is_a_key_and_a_slot_like_any_other)
{
    struct probe *p = probe_new(5);
    CHECK_EQ(slot_of(p, 0), -1);
    CHECK(probe_put(p, 0, 0));
    CHECK_EQ(slot_of(p, 0), 0);
    CHECK_EQ(slot_of(p, 5), -1);
    CHECK(probe_delete(p, 0));
    CHECK_EQ(slot_of(p, 0), -1);
    probe_free(p);
}
TEST(keys_that_begin_at_the_same_cell_stay_apart)
{
    struct probe *p = probe_new(5); /* 1, 6 and 11 all begin at cell 1 */
    CHECK(probe_put(p, 1, 10)); CHECK(probe_put(p, 6, 60)); CHECK(probe_put(p, 11, 110));
    CHECK_EQ(slot_of(p, 1), 10); CHECK_EQ(slot_of(p, 6), 60); CHECK_EQ(slot_of(p, 11), 110);
    CHECK_EQ(slot_of(p, 16), -1);
    probe_free(p);
}
TEST(the_search_goes_on_at_the_start_of_the_array)
{
    struct probe *p = probe_new(5); /* 4, 9 and 14 all begin at the last cell */
    CHECK(probe_put(p, 4, 40)); CHECK(probe_put(p, 9, 90)); CHECK(probe_put(p, 14, 140));
    CHECK_EQ(slot_of(p, 4), 40); CHECK_EQ(slot_of(p, 9), 90); CHECK_EQ(slot_of(p, 14), 140);
    probe_free(p);
}
TEST(deleting_a_key_leaves_the_keys_behind_it)
{
    struct probe *p = probe_new(5);
    probe_put(p, 4, 40); probe_put(p, 9, 90); probe_put(p, 14, 140);
    CHECK(probe_delete(p, 4));
    CHECK_EQ(slot_of(p, 4), -1);
    CHECK_EQ(slot_of(p, 9), 90);
    CHECK_EQ(slot_of(p, 14), 140);
    CHECK(probe_delete(p, 9));
    CHECK_EQ(slot_of(p, 14), 140);
    probe_free(p);
}
TEST(delete_says_whether_the_key_was_there)
{
    struct probe *p = probe_new(5); probe_put(p, 4, 40);
    CHECK(!probe_delete(p, 9));
    CHECK(probe_delete(p, 4));
    CHECK(!probe_delete(p, 4));
    probe_free(p);
}
TEST(a_key_that_is_put_again_has_one_copy)
{
    struct probe *p = probe_new(5);
    probe_put(p, 4, 40); probe_put(p, 9, 90);
    CHECK(probe_put(p, 9, 91));
    CHECK_EQ(slot_of(p, 9), 91);
    CHECK(probe_delete(p, 9));
    CHECK_EQ(slot_of(p, 9), -1); /* no second copy comes to light */
    probe_free(p);
}
TEST(also_when_a_cell_before_it_was_deleted)
{
    struct probe *p = probe_new(5);
    probe_put(p, 4, 40); probe_put(p, 9, 90); /* 9 stands behind 4 */
    CHECK(probe_delete(p, 4));
    CHECK(probe_put(p, 9, 91));
    CHECK_EQ(slot_of(p, 9), 91);
    CHECK(probe_delete(p, 9));
    CHECK_EQ(slot_of(p, 9), -1);
    probe_free(p);
}
TEST(a_full_table_takes_no_new_key)
{
    struct probe *p = probe_new(3);
    CHECK(probe_put(p, 1, 10)); CHECK(probe_put(p, 2, 20)); CHECK(probe_put(p, 3, 30));
    CHECK(!probe_put(p, 4, 40));
    CHECK_EQ(slot_of(p, 4), -1);
    CHECK(probe_put(p, 2, 21)); /* but it changes one it has */
    CHECK_EQ(slot_of(p, 1), 10); CHECK_EQ(slot_of(p, 2), 21); CHECK_EQ(slot_of(p, 3), 30);
    probe_free(p);
}
TEST(the_room_of_a_deleted_key_is_used_again)
{
    struct probe *p = probe_new(3);
    probe_put(p, 1, 10); probe_put(p, 2, 20); probe_put(p, 3, 30);
    for (int key = 4; key < 40; key++) { CHECK(probe_delete(p, key - 3)); CHECK(probe_put(p, key, 10 * key)); }
    CHECK_EQ(slot_of(p, 37), 370); CHECK_EQ(slot_of(p, 38), 380); CHECK_EQ(slot_of(p, 39), 390);
    CHECK(!probe_put(p, 40, 400));
    probe_free(p);
}
TEST(a_search_ends_even_when_every_cell_was_used)
{
    struct probe *p = probe_new(5);
    for (int key = 0; key < 5; key++) probe_put(p, key, key);
    CHECK_EQ(slot_of(p, 7), -1); /* all cells hold a key */
    for (int key = 0; key < 5; key++) CHECK(probe_delete(p, key));
    CHECK_EQ(slot_of(p, 7), -1); /* all cells are deleted */
    CHECK(!probe_delete(p, 7));
    CHECK(probe_put(p, 7, 70));
    CHECK_EQ(slot_of(p, 7), 70);
    probe_free(p);
}
TEST(a_table_of_a_single_cell)
{
    struct probe *p = probe_new(1);
    CHECK(probe_put(p, INT_MAX, 1));
    CHECK(!probe_put(p, 0, 2));
    CHECK_EQ(slot_of(p, INT_MAX), 1);
    CHECK(probe_delete(p, INT_MAX));
    CHECK(probe_put(p, 0, 2)); CHECK_EQ(slot_of(p, 0), 2);
    probe_free(p);
}
TEST(it_agrees_with_a_simple_list)
{
    enum { CELLS = 13, KEYS = 40 }; int list[KEYS]; int live = 0; unsigned random = 7; struct probe *p = probe_new(CELLS); /* list[key] is its slot, or -1 */
    for (int key = 0; key < KEYS; key++) list[key] = -1;
    for (int step = 0; step < 20000; step++) {
        int key = (random = random * 1103515245 + 12345) / 65536 % KEYS, what = (random = random * 1103515245 + 12345) / 65536 % 3;
        if (what == 0) { bool fits = list[key] >= 0 || live < CELLS; CHECK_EQ(probe_put(p, key, step), fits); if (fits) { live += list[key] < 0; list[key] = step; } }
        else if (what == 1) { CHECK_EQ(probe_delete(p, key), list[key] >= 0); live -= list[key] >= 0; list[key] = -1; }
        else CHECK_EQ(slot_of(p, key), list[key]);
    }
    for (int key = 0; key < KEYS; key++) CHECK_EQ(slot_of(p, key), list[key]);
    probe_free(p);
}
TEST(free_releases_everything)
{
    long before = heap.held; struct probe *p = probe_new(100);
    CHECK(p != NULL);
    probe_free(p);
    CHECK_EQ(heap.held, before);
    for (int granted = 0; granted < 3; granted++) {
        heap.grants = granted; /* so many requests succeed, the next one fails */
        p = probe_new(100); heap.grants = -1;
        if (granted == 0) CHECK(p == NULL);
        if (p) probe_free(p);
        CHECK_EQ(heap.held, before);
    }
}
