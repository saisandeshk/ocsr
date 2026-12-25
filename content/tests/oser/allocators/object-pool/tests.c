#include "check.h"
#include "heap.h"

struct connection {
    uint32_t id;
    uint64_t bytes;
};
struct pool;
struct pool *pool_new(size_t slots);
struct connection *pool_take(struct pool *p);
void pool_give(struct pool *p, struct connection *c);
void pool_free(struct pool *p);

static struct pool *pool_of(size_t slots)
{
    struct pool *p = pool_new(slots);
    CHECK(p != NULL);
    return p;
}
static struct connection *open_connection(struct pool *p, uint32_t id, uint64_t bytes)
{
    struct connection *c = pool_take(p);
    CHECK(c != NULL);
    *c = (struct connection){ id, bytes };
    return c;
}

TEST(a_pool_has_as_many_slots_as_it_was_made_with)
{
    struct pool *p = pool_of(2);
    struct connection *a = open_connection(p, 1, 100), *b = open_connection(p, 2, 200);
    CHECK(a != b);
    CHECK(pool_take(p) == NULL);
    CHECK(pool_take(p) == NULL);
    pool_free(p);
}
TEST(every_record_has_a_place_of_its_own)
{
    struct pool *p = pool_of(5);
    struct connection *c[5];
    for (int i = 0; i < 5; i++) c[i] = open_connection(p, i, UINT64_MAX - i);
    for (int i = 0; i < 5; i++) {
        CHECK_EQ((uintptr_t)c[i] % _Alignof(struct connection), 0);
        CHECK_EQ(c[i]->id, i);
        CHECK_EQ(c[i]->bytes, UINT64_MAX - i);
    }
    pool_free(p);
}
TEST(a_returned_slot_can_be_taken_again)
{
    struct pool *p = pool_of(2);
    struct connection *a = open_connection(p, 1, 100), *b = open_connection(p, 2, 200);
    pool_give(p, a);
    struct connection *c = open_connection(p, 3, 300);
    CHECK_EQ(c->id, 3);
    CHECK_EQ(c->bytes, 300);
    CHECK_EQ(b->id, 2);
    CHECK_EQ(b->bytes, 200);
    CHECK(pool_take(p) == NULL);
    pool_free(p);
}
TEST(slots_come_back_in_any_order)
{
    struct pool *p = pool_of(6);
    struct connection *c[6];
    for (int i = 0; i < 6; i++) c[i] = open_connection(p, i, 10 * i);
    pool_give(p, c[3]); pool_give(p, c[0]); pool_give(p, c[5]);
    c[3] = open_connection(p, 13, 130); c[0] = open_connection(p, 10, 100); c[5] = open_connection(p, 15, 150);
    CHECK(pool_take(p) == NULL);
    static const uint32_t ids[] = { 10, 1, 2, 13, 4, 15 };
    for (int i = 0; i < 6; i++) {
        CHECK_EQ(c[i]->id, ids[i]);
        CHECK_EQ(c[i]->bytes, 10 * ids[i]);
    }
    pool_free(p);
}
TEST(records_in_use_may_hold_any_bytes)
{
    /* A pool that keeps something for itself in a slot that is in use loses it here. */
    struct pool *p = pool_of(4);
    struct connection *c[4], full;
    memset(&full, 0xFF, sizeof full);
    for (int round = 0; round < 3; round++) {
        for (int i = 0; i < 4; i++) {
            c[i] = pool_take(p);
            CHECK(c[i] != NULL);
            memset(c[i], 0xFF, sizeof full);
        }
        CHECK(pool_take(p) == NULL);
        for (int i = 0; i < 4; i++) {
            for (int k = i; k < 4; k++) CHECK_MEM(c[k], &full, sizeof full);
            pool_give(p, c[i]);
        }
    }
    pool_free(p);
}
TEST(no_slot_is_lost_over_time)
{
    struct pool *p = pool_of(3);
    struct connection *old = open_connection(p, 0, 0);
    for (uint32_t i = 1; i <= 1000; i++) {
        struct connection *a = open_connection(p, i, i), *b = open_connection(p, i, i);
        CHECK(a != b && a != old && b != old);
        CHECK(pool_take(p) == NULL);
        pool_give(p, i % 2 ? a : b);
        pool_give(p, i % 2 ? b : a);
    }
    CHECK_EQ(old->id, 0);
    pool_free(p);
}
TEST(only_a_new_pool_asks_for_memory)
{
    long held = heap.held;
    struct pool *p = pool_of(10);
    long taken = heap.taken;
    struct connection *c[10];
    for (int i = 0; i < 10; i++) c[i] = open_connection(p, i, i);
    for (int i = 0; i < 5; i++) pool_give(p, c[i]);
    CHECK_EQ(heap.taken, taken);
    pool_free(p); /* five are still in use */
    CHECK_EQ(heap.held, held);
    heap_check();
}
TEST(without_memory_there_is_no_pool)
{
    long held = heap.held;
    struct pool *p = NULL;
    for (int grants = 0; p == NULL && grants < 10; grants++) {
        CHECK_EQ(heap.held, held); /* half a pool is released */
        heap.grants = grants;
        p = pool_new(4);
        heap.grants = -1;
        if (grants == 0) CHECK(p == NULL);
    }
    CHECK(p != NULL);
    pool_free(p);
    CHECK_EQ(heap.held, held);
}
TEST(more_slots_than_memory_can_have_are_refused)
{
    /* Times the size of a slot, these are larger than a size_t. */
    CHECK(pool_new(SIZE_MAX) == NULL);
    for (size_t size = sizeof(struct connection); size <= 64; size += 8) CHECK(pool_new(SIZE_MAX / size + 2) == NULL);
}
TEST_WITHIN(a_large_pool_is_as_fast_as_a_small_one, 3)
{
    enum { N = 200000 };
    static struct connection *c[N];
    struct pool *p = pool_of(N);
    for (int round = 0; round < 3; round++) {
        for (int i = 0; i < N; i++) c[i] = open_connection(p, i, i);
        CHECK(pool_take(p) == NULL);
        for (int i = 0; i < N; i++) pool_give(p, c[i]);
    }
    pool_free(p);
}
