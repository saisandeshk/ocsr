#include "check.h"
#include "heap.h"

struct lru; struct lru_counts { long hits, misses, evictions; };
struct lru *lru_new(size_t capacity);
bool lru_put(struct lru *c, const char *key, int value);
bool lru_get(struct lru *c, const char *key, int *value);
bool lru_delete(struct lru *c, const char *key);
struct lru_counts lru_counts(const struct lru *c);
void lru_free(struct lru *c);

/* What get says: the value, or -1 for a miss. */
static int get(struct lru *c, const char *key) { int value = -1; return lru_get(c, key, &value) ? value : -1; }
static struct lru *with_a_and_b(void)
{
    struct lru *c = lru_new(2);
    CHECK(c != NULL);
    CHECK(lru_put(c, "a", 1)); CHECK(lru_put(c, "b", 2));
    return c;
}

TEST(a_value_is_found_by_its_key)
{
    struct lru *c = with_a_and_b();
    CHECK_EQ(get(c, "a"), 1);
    CHECK_EQ(get(c, "b"), 2);
    CHECK_EQ(get(c, "c"), -1);
    lru_free(c);
}
TEST(putting_a_key_again_changes_its_value)
{
    struct lru *c = with_a_and_b();
    CHECK(lru_put(c, "a", 10));
    CHECK_EQ(get(c, "a"), 10);
    CHECK_EQ(get(c, "b"), 2); /* nothing had to leave */
    CHECK_EQ(lru_counts(c).evictions, 0);
    lru_free(c);
}
TEST(at_capacity_the_oldest_record_leaves)
{
    struct lru *c = with_a_and_b();
    CHECK(lru_put(c, "c", 3));
    CHECK_EQ(get(c, "a"), -1);
    CHECK_EQ(get(c, "b"), 2);
    CHECK_EQ(get(c, "c"), 3);
    lru_free(c);
}
TEST(a_record_that_was_read_stays)
{
    struct lru *c = with_a_and_b();
    CHECK_EQ(get(c, "a"), 1);
    CHECK(lru_put(c, "c", 3));
    CHECK_EQ(get(c, "b"), -1);
    CHECK_EQ(get(c, "a"), 1);
    CHECK_EQ(get(c, "c"), 3);
    lru_free(c);
}
TEST(a_record_that_was_changed_stays)
{
    struct lru *c = with_a_and_b();
    CHECK(lru_put(c, "a", 10));
    CHECK(lru_put(c, "c", 3));
    CHECK_EQ(get(c, "b"), -1);
    CHECK_EQ(get(c, "a"), 10);
    CHECK(!lru_delete(c, "b")); /* b's slot is c's now */
    CHECK_EQ(get(c, "c"), 3);
    lru_free(c);
}
TEST(a_miss_changes_nothing)
{
    struct lru *c = with_a_and_b();
    CHECK_EQ(get(c, "x"), -1); CHECK_EQ(get(c, "y"), -1);
    CHECK(lru_put(c, "c", 3));
    CHECK_EQ(get(c, "a"), -1);
    CHECK_EQ(get(c, "b"), 2);
    lru_free(c);
}
TEST(a_deleted_key_is_gone_and_leaves_room)
{
    struct lru *c = with_a_and_b();
    CHECK(lru_delete(c, "a"));
    CHECK_EQ(get(c, "a"), -1);
    CHECK(!lru_delete(c, "a"));
    CHECK(lru_put(c, "c", 3));
    CHECK_EQ(get(c, "b"), 2);
    CHECK_EQ(get(c, "c"), 3);
    CHECK_EQ(get(c, "a"), -1); /* and does not come back with c's value */
    CHECK_EQ(lru_counts(c).evictions, 0);
    lru_free(c);
}
TEST(everything_can_be_deleted_and_put_back)
{
    struct lru *c = with_a_and_b();
    CHECK(lru_delete(c, "b")); CHECK(lru_delete(c, "a"));
    CHECK(lru_put(c, "c", 3)); CHECK(lru_put(c, "d", 4)); CHECK(lru_put(c, "e", 5));
    CHECK_EQ(get(c, "c"), -1);
    CHECK_EQ(get(c, "d"), 4);
    CHECK_EQ(get(c, "e"), 5);
    lru_free(c);
}
TEST(a_cache_for_one_record)
{
    struct lru *c = lru_new(1);
    CHECK(lru_put(c, "a", 1)); CHECK(lru_put(c, "b", 2));
    CHECK_EQ(get(c, "a"), -1);
    CHECK_EQ(get(c, "b"), 2);
    CHECK(lru_put(c, "b", 3));
    CHECK_EQ(get(c, "b"), 3);
    CHECK_EQ(lru_counts(c).evictions, 1);
    lru_free(c);
}
TEST(hits_misses_and_evictions_are_counted)
{
    struct lru *c = with_a_and_b();
    get(c, "a"); get(c, "a"); get(c, "x");
    lru_put(c, "c", 3); lru_put(c, "d", 4); lru_delete(c, "c"); lru_delete(c, "x");
    get(c, "c");
    CHECK_EQ(lru_counts(c).hits, 2);
    CHECK_EQ(lru_counts(c).misses, 2);
    CHECK_EQ(lru_counts(c).evictions, 2);
    lru_free(c);
}
TEST(keys_are_copied_whole)
{
    struct lru *c = lru_new(3); char key[600]; memset(key, 'k', sizeof key); key[599] = 0;
    CHECK(lru_put(c, key, 1)); key[598] = 'x'; CHECK(lru_put(c, key, 2)); /* they differ in the last letter */
    CHECK_EQ(get(c, key), 2); key[598] = 'k'; CHECK_EQ(get(c, key), 1);
    CHECK(lru_put(c, "", 3)); CHECK_EQ(get(c, ""), 3);
    lru_free(c);
}
TEST(when_memory_is_refused_nothing_has_changed)
{
    struct lru *c = with_a_and_b(); char key[600]; memset(key, 'k', sizeof key); key[599] = 0;
    heap.grants = 0; /* from here on malloc and realloc return NULL */
    bool put = lru_put(c, key, 3);
    heap.grants = -1;
    CHECK(!put);
    CHECK_EQ(get(c, key), -1);
    CHECK_EQ(lru_counts(c).evictions, 0);
    CHECK_EQ(get(c, "a"), 1);
    CHECK_EQ(get(c, "b"), 2);
    CHECK(lru_put(c, key, 3)); CHECK_EQ(get(c, key), 3); CHECK_EQ(get(c, "a"), -1);
    lru_free(c);
}

/* The plainest cache there is: records in an array, the last used first. */
static struct { int key, value; } simple[4]; static int used;
static int simple_find(int key) { for (int i = 0; i < used; i++) if (simple[i].key == key) return i; return -1; }
static void simple_remove(int at) { memmove(&simple[at], &simple[at + 1], sizeof *simple * (size_t)(--used - at)); }
static void simple_insert(int key, int value) { memmove(&simple[1], &simple[0], sizeof *simple * (size_t)used++); simple[0].key = key; simple[0].value = value; }
TEST(it_agrees_with_the_plainest_cache)
{
    struct lru *c = lru_new(4); unsigned random = 3; char key[16]; struct lru_counts want = { 0, 0, 0 };
    for (int step = 0; step < 20000; step++) {
        int k = (random = random * 1103515245 + 12345) / 65536 % 9, what = (random = random * 1103515245 + 12345) / 65536 % 5, at = simple_find(k); snprintf(key, sizeof key, "key%d", k);
        if (what < 2) { CHECK(lru_put(c, key, step)); if (at >= 0) simple_remove(at); else if (used == 4) { used--; want.evictions++; } simple_insert(k, step); }
        else if (what == 2) { CHECK_EQ(lru_delete(c, key), at >= 0); if (at >= 0) simple_remove(at); }
        else { int value = at >= 0 ? simple[at].value : -1; CHECK_EQ(get(c, key), value); if (at >= 0) { want.hits++; simple_remove(at); simple_insert(k, value); } else want.misses++; }
    }
    CHECK_EQ(lru_counts(c).hits, want.hits); CHECK_EQ(lru_counts(c).misses, want.misses); CHECK_EQ(lru_counts(c).evictions, want.evictions);
    lru_free(c);
}
TEST_WITHIN(fifty_thousand_records_are_no_trouble, 2)
{
    int records = 50000; struct lru *c = lru_new((size_t)records); char key[16];
    for (int i = 0; i < records; i++) { snprintf(key, sizeof key, "key%d", i); CHECK(lru_put(c, key, i)); }
    for (int i = 0; i < 150000; i++) { int k = (int)(i * 7919L % records); snprintf(key, sizeof key, "key%d", k); CHECK_EQ(get(c, key), k); }
    CHECK_EQ(lru_counts(c).evictions, 0);
    lru_free(c);
}
TEST(free_releases_everything)
{
    long before = heap.held; struct lru *c = lru_new(10); char key[16];
    CHECK(c != NULL);
    for (int i = 0; i < 100; i++) { snprintf(key, sizeof key, "key%d", i % 30); lru_put(c, key, i); if (i % 7 == 0) lru_delete(c, key); }
    lru_free(c);
    CHECK_EQ(heap.held, before);
}
