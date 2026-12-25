#include "check.h"
#include "heap.h"

typedef bool summing(const unsigned char *bytes, size_t size, const size_t *offsets, size_t n, uint64_t *sum);
summing sum_trace, sum_trace_split;

enum { UNTOUCHED = 12345 };
static uint64_t sum_of(summing *f, const unsigned char *bytes, size_t size, const size_t *offsets, size_t n)
{
    uint64_t sum = UNTOUCHED;
    CHECK(f(bytes, size, offsets, n, &sum));
    return sum;
}

TEST(the_bytes_at_the_offsets_are_added)
{
    static const unsigned char bytes[] = { 2, 5, 8 };
    static const size_t offsets[] = { 2, 0, 2 };
    CHECK_EQ(sum_of(sum_trace, bytes, 3, offsets, 3), 18);
}
TEST(two_partial_sums_give_the_same_total)
{
    static const unsigned char bytes[] = { 1, 10, 100 };
    static const size_t offsets[] = { 2, 0, 1, 1, 0 };
    static const uint64_t totals[] = { 0, 100, 101, 111, 121, 122 };
    for (size_t n = 0; n <= 5; n++) /* an even or an odd number of them */
        CHECK_EQ(sum_of(sum_trace_split, bytes, 3, offsets, n), totals[n]);
}
TEST(no_offsets_have_the_sum_zero)
{
    CHECK_EQ(sum_of(sum_trace, (const unsigned char *)"abc", 3, NULL, 0), 0);
}
TEST(a_byte_is_never_negative)
{
    static const unsigned char bytes[] = { 0, 127, 128, 255 };
    static const size_t offsets[] = { 0, 1, 2, 3 };
    CHECK_EQ(sum_of(sum_trace, bytes, 4, offsets, 4), 510);
    CHECK_EQ(sum_of(sum_trace_split, bytes, 4, offsets, 4), 510);
}
TEST(an_offset_behind_the_last_byte_is_refused)
{
    /* The array ends where memory ends: reading one byte more is a crash. */
    const unsigned char *bytes = at_the_edge("\2\5\10", 3);
    static const size_t inside[] = { 2 }, behind[] = { 3 }, far[] = { SIZE_MAX }, half[] = { SIZE_MAX / 2 + 1 };
    uint64_t sum = UNTOUCHED;
    CHECK_EQ(sum_of(sum_trace, bytes, 3, inside, 1), 8);
    CHECK(!sum_trace(bytes, 3, behind, 1, &sum));
    CHECK(!sum_trace(bytes, 3, far, 1, &sum));
    CHECK(!sum_trace(bytes, 3, half, 1, &sum));
    CHECK(!sum_trace_split(bytes, 3, behind, 1, &sum));
    CHECK(!sum_trace_split(bytes, 3, far, 1, &sum));
    CHECK(!sum_trace(bytes + 3, 0, (const size_t[]){ 0 }, 1, &sum)); /* an empty array has no byte 0 */
}
TEST(one_bad_offset_leaves_the_sum_as_it_was)
{
    const unsigned char *bytes = at_the_edge("\2\5\10", 3);
    for (size_t bad = 0; bad < 5; bad++) {
        size_t offsets[] = { 0, 1, 2, 1, 0 };
        offsets[bad] = 3;
        uint64_t sum = UNTOUCHED;
        CHECK(!sum_trace(bytes, 3, offsets, 5, &sum));
        CHECK_EQ(sum, UNTOUCHED);
        CHECK(!sum_trace_split(bytes, 3, offsets, 5, &sum));
        CHECK_EQ(sum, UNTOUCHED);
    }
}
TEST(a_long_trace_has_a_sum_beyond_32_bits)
{
    /* Seventeen million offsets, all 0. Memory that nobody has written takes no room. */
    enum { N = 17000000 };
    const size_t *zeros = mmap(NULL, N * sizeof *zeros, PROT_READ, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    CHECK(zeros != MAP_FAILED);
    static const unsigned char bytes[] = { 255 };
    CHECK_EQ(sum_of(sum_trace, bytes, 1, zeros, N), 4335000000);
    CHECK_EQ(sum_of(sum_trace_split, bytes, 1, zeros, N), 4335000000);
}
