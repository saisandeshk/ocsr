#include "check.h"
#include "heap.h"
#include <limits.h>

struct store;
struct store *store_new(size_t slots);
long store_add(struct store *s, int record);
bool store_get(const struct store *s, long handle, int *record);
bool store_remove(struct store *s, long handle);
void store_free(struct store *s);

/* The record in a slot, which must be there. */
static int record_in(const struct store *s, long handle) { int record = -1; CHECK(store_get(s, handle, &record)); return record; }
/* A store of this many slots, all taken: slot n holds 1000 + n. */
static struct store *full(size_t slots)
{
    struct store *s = store_new(slots); bool *seen = calloc(slots, 1); long handle; int n;
    CHECK(s != NULL);
    for (size_t i = 0; i < slots; i++) { handle = store_add(s, 0); CHECK(handle >= 0); CHECK((size_t)handle < slots); CHECK(!seen[handle]); seen[handle] = true; }
    for (size_t i = 0; i < slots; i++) CHECK(store_remove(s, (long)i));
    for (size_t i = 0; i < slots; i++) { handle = store_add(s, -7); CHECK(handle >= 0); }
    CHECK_EQ(store_add(s, 1), -1);
    for (size_t i = 0; i < slots; i++) CHECK(store_get(s, (long)i, &n));
    free(seen); return s;
}

TEST(a_record_is_found_by_its_handle)
{
    struct store *s = store_new(4);
    CHECK(s != NULL);
    long a = store_add(s, 10), b = store_add(s, 20);
    CHECK(a >= 0); CHECK(b >= 0); CHECK(a != b);
    CHECK_EQ(record_in(s, a), 10);
    CHECK_EQ(record_in(s, b), 20);
    store_free(s);
}
TEST(a_full_store_takes_nothing_more)
{
    struct store *s = store_new(2); long a = store_add(s, 10), b = store_add(s, 20);
    CHECK_EQ(store_add(s, 30), -1);
    CHECK_EQ(record_in(s, a), 10);
    CHECK_EQ(record_in(s, b), 20);
    store_free(s);
}
TEST(a_removed_records_slot_is_used_again)
{
    struct store *s = store_new(2); long a = store_add(s, 10), b = store_add(s, 20);
    CHECK(store_remove(s, a));
    long c = store_add(s, 30);
    CHECK_EQ(c, a); /* the only free slot */
    CHECK_EQ(record_in(s, c), 30);
    CHECK_EQ(record_in(s, b), 20);
    CHECK_EQ(store_add(s, 40), -1);
    store_free(s);
}
TEST(a_free_slot_holds_no_record)
{
    struct store *s = store_new(3); int record;
    for (long slot = 0; slot < 3; slot++) CHECK(!store_get(s, slot, &record));
    long a = store_add(s, 10); store_add(s, 20);
    CHECK(store_remove(s, a));
    CHECK(!store_get(s, a, &record));
    store_free(s);
}
TEST(a_record_can_be_removed_only_once)
{
    struct store *s = store_new(2); long a = store_add(s, 10); store_add(s, 20); int record;
    CHECK(store_remove(s, a));
    CHECK(!store_remove(s, a));
    CHECK(!store_get(s, a, &record)); /* still free */
    CHECK_EQ(store_add(s, 30), a);
    store_free(s);
}
TEST(a_handle_that_never_was_finds_nothing)
{
    struct store *s = full(70); int record; long wild[] = { -1, 70, 71, 127, 128, 1000000000, LONG_MAX, LONG_MIN };
    for (size_t i = 0; i < sizeof wild / sizeof *wild; i++) { CHECK(!store_get(s, wild[i], &record)); CHECK(!store_remove(s, wild[i])); }
    CHECK_EQ(store_add(s, 1), -1);
    store_free(s);
}
TEST(every_slot_of_many_words_is_a_slot_of_its_own)
{
    struct store *s = store_new(200); long handle[200];
    for (int i = 0; i < 200; i++) handle[i] = store_add(s, i);
    for (int i = 0; i < 200; i++) CHECK_EQ(record_in(s, handle[i]), i);
    store_free(s);
}
TEST(removing_one_record_leaves_all_others)
{
    struct store *s = store_new(130); long handle[130]; int record;
    for (int i = 0; i < 130; i++) handle[i] = store_add(s, i);
    for (int gone = 0; gone < 130; gone += 7) CHECK(store_remove(s, handle[gone]));
    for (int i = 0; i < 130; i++) if (i % 7) CHECK_EQ(record_in(s, handle[i]), i); else CHECK(!store_get(s, handle[i], &record));
    store_free(s);
}
TEST(there_are_exactly_as_many_slots_as_asked_for)
{
    size_t sizes[] = { 1, 7, 8, 9, 31, 32, 33, 63, 64, 65, 127, 128, 129 };
    for (size_t i = 0; i < sizeof sizes / sizeof *sizes; i++) store_free(full(sizes[i]));
}
TEST_WITHIN(a_hundred_thousand_slots_are_filled_quickly, 2)
{
    int slots = 100000; struct store *s = store_new((size_t)slots);
    for (int i = 0; i < slots; i++) CHECK(store_add(s, i) >= 0);
    CHECK_EQ(store_add(s, 1), -1);
    store_free(s);
}
TEST(free_releases_everything)
{
    long before = heap.held; struct store *s = store_new(100);
    CHECK(s != NULL);
    for (int i = 0; i < 50; i++) store_add(s, i);
    store_free(s);
    CHECK_EQ(heap.held, before);
    for (int granted = 0; granted < 4; granted++) {
        heap.grants = granted; /* so many requests succeed, the next one fails */
        s = store_new(100); heap.grants = -1;
        if (granted == 0) CHECK(s == NULL);
        if (s) store_free(s);
        CHECK_EQ(heap.held, before);
    }
}
