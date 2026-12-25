#include "check.h"
#include "heap.h"

void *aligned_malloc(size_t size, size_t alignment);
void aligned_free(void *ptr);

#define IS_ALIGNED(p, alignment) ((uintptr_t)(p) % (alignment) == 0)

TEST(the_address_is_a_multiple_of_the_alignment)
{
    void *p = aligned_malloc(24, 64);
    CHECK(p != NULL);
    CHECK_EQ((uintptr_t)p % 64, 0);
    aligned_free(p);
}
TEST(every_power_of_two_from_8_on_works)
{
    for (size_t alignment = 8; alignment <= 65536; alignment *= 2) {
        void *p = aligned_malloc(100, alignment);
        CHECK(p != NULL);
        CHECK(IS_ALIGNED(p, alignment));
        aligned_free(p);
    }
}
TEST(every_byte_can_be_written)
{
    /* What was written behind the block of malloc is noticed when that block is freed. */
    for (size_t alignment = 8; alignment <= 256; alignment *= 2)
        for (size_t size = 1; size <= 130; size++) {
            unsigned char *p = aligned_malloc(size, alignment);
            CHECK(p != NULL);
            memset(p, 0xEE, size);
            aligned_free(p);
        }
}
TEST(blocks_are_released_in_any_order)
{
    unsigned char *p[5];
    long held = heap.held;
    for (int i = 0; i < 5; i++) {
        p[i] = aligned_malloc(24, 64);
        CHECK(p[i] != NULL);
        memset(p[i], i, 24);
    }
    static const int order[] = { 2, 0, 4, 1, 3 };
    for (int k = 0; k < 5; k++) {
        for (int j = k; j < 5; j++) /* the others still hold what they held */
            for (int b = 0; b < 24; b++) CHECK_EQ(p[order[j]][b], order[j]);
        aligned_free(p[order[k]]);
    }
    CHECK_EQ(heap.held, held);
    heap_check();
}
TEST(an_alignment_that_is_no_power_of_two_is_refused)
{
    static const size_t bad[] = { 0, 9, 12, 24, 48, 100, 4095, 4097, SIZE_MAX };
    long held = heap.held;
    for (size_t i = 0; i < sizeof bad / sizeof *bad; i++) CHECK(aligned_malloc(24, bad[i]) == NULL);
    CHECK_EQ(heap.held, held);
}
TEST(an_alignment_smaller_than_that_of_a_pointer_is_refused)
{
    CHECK(aligned_malloc(24, 1) == NULL);
    CHECK(aligned_malloc(24, 2) == NULL);
    CHECK(aligned_malloc(24, 4) == NULL);
}
TEST(without_memory_the_answer_is_null)
{
    long held = heap.held;
    heap.grants = 0;
    void *p = aligned_malloc(24, 64);
    heap.grants = -1;
    CHECK(p == NULL);
    CHECK_EQ(heap.held, held);
}
TEST(a_size_that_leaves_no_room_for_the_rest_is_refused)
{
    /* With padding and bookkeeping added, these are larger than a size_t. */
    for (size_t less = 0; less < 300; less++) {
        CHECK(aligned_malloc(SIZE_MAX - less, 8) == NULL);
        CHECK(aligned_malloc(SIZE_MAX - less, 256) == NULL);
    }
}
TEST(a_size_and_an_alignment_can_be_too_large_together)
{
    size_t half = (size_t)1 << 63;
    CHECK(aligned_malloc(24, half) == NULL);
    CHECK(aligned_malloc(half - 1, half) == NULL);
    CHECK(aligned_malloc(half, half) == NULL);
    CHECK(aligned_malloc(half + 24, half) == NULL);
}
