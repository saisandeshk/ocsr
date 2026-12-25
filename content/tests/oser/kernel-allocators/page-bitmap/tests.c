#include "check.h"
#include "heap.h"
#include <limits.h>

struct frames;
struct frames *frames_new(size_t count);
bool frames_reserve(struct frames *f, long frame);
long frames_claim(struct frames *f);
bool frames_return(struct frames *f, long frame);
size_t frames_longest_run(const struct frames *f);
void frames_free(struct frames *f);

/* So many frames, and these reserved. The list ends with -1. */
static struct frames *with(size_t count, const long *reserved)
{
    struct frames *f = frames_new(count);
    CHECK(f != NULL);
    for (; *reserved >= 0; reserved++) CHECK(frames_reserve(f, *reserved));
    return f;
}
#define WITH(count, ...) with(count, (long[]){ __VA_ARGS__, -1 })
/* Claims every free frame, each of which has to be a new one, and says how many there were. */
static size_t claim_all(struct frames *f, size_t count)
{
    bool *seen = calloc(count, 1); size_t n = 0;
    for (long frame; (frame = frames_claim(f)) != -1; n++) { CHECK(frame >= 0); CHECK((size_t)frame < count); CHECK(!seen[frame]); seen[frame] = true; }
    free(seen); return n;
}

TEST(frames_0_and_4_reserved_leave_a_run_of_3)
{
    struct frames *f = WITH(8, 0, 4);
    CHECK_EQ(frames_longest_run(f), 3);
    frames_free(f);
}
TEST(a_claimed_frame_belongs_to_one_only)
{
    struct frames *f = frames_new(3);
    CHECK(f != NULL);
    long a = frames_claim(f), b = frames_claim(f), c = frames_claim(f);
    CHECK(a >= 0 && a < 3); CHECK(b >= 0 && b < 3); CHECK(c >= 0 && c < 3);
    CHECK(a != b); CHECK(b != c); CHECK(a != c);
    CHECK_EQ(frames_claim(f), -1);
    frames_free(f);
}
TEST(a_reserved_frame_is_never_handed_out)
{
    struct frames *f = WITH(6, 1, 2, 5);
    for (int i = 0; i < 3; i++) { long frame = frames_claim(f); CHECK(frame == 0 || frame == 3 || frame == 4); }
    CHECK_EQ(frames_claim(f), -1);
    frames_free(f);
}
TEST(a_returned_frame_can_be_claimed_again)
{
    struct frames *f = frames_new(4);
    CHECK_EQ(claim_all(f, 4), 4);
    CHECK(frames_return(f, 2));
    CHECK_EQ(frames_longest_run(f), 1);
    CHECK_EQ(frames_claim(f), 2); /* the only free one */
    CHECK_EQ(frames_longest_run(f), 0);
    frames_free(f);
}
TEST(a_frame_can_be_returned_only_once)
{
    struct frames *f = frames_new(4); long a = frames_claim(f);
    CHECK(frames_return(f, a));
    CHECK(!frames_return(f, a));
    CHECK_EQ(claim_all(f, 4), 4);
    frames_free(f);
}
TEST(a_frame_nobody_claimed_cannot_be_returned)
{
    struct frames *f = frames_new(4);
    CHECK(f != NULL);
    for (long frame = 0; frame < 4; frame++) CHECK(!frames_return(f, frame));
    CHECK_EQ(frames_longest_run(f), 4);
    frames_free(f);
}
TEST(a_reserved_frame_cannot_be_returned)
{
    struct frames *f = WITH(8, 0, 4);
    CHECK(!frames_return(f, 4));
    CHECK_EQ(frames_longest_run(f), 3);
    CHECK_EQ(claim_all(f, 8), 6);
    CHECK(!frames_return(f, 0));
    CHECK_EQ(frames_claim(f), -1);
    frames_free(f);
}
TEST(only_a_free_frame_can_be_reserved)
{
    struct frames *f = frames_new(4); long a = frames_claim(f);
    CHECK(!frames_reserve(f, a));
    CHECK(frames_return(f, a)); /* it is still a claimed one */
    CHECK(frames_reserve(f, a));
    CHECK(!frames_reserve(f, a));
    CHECK(!frames_return(f, a));
    frames_free(f);
}
TEST(numbers_that_are_no_frames_are_refused)
{
    struct frames *f = frames_new(70); long wild[] = { -1, 70, 71, 127, 128, 1000000000, LONG_MAX, LONG_MIN };
    CHECK_EQ(claim_all(f, 70), 70);
    for (size_t i = 0; i < sizeof wild / sizeof *wild; i++) { CHECK(!frames_return(f, wild[i])); CHECK(!frames_reserve(f, wild[i])); }
    CHECK_EQ(frames_longest_run(f), 0);
    frames_free(f);
}
TEST(a_run_goes_on_from_one_word_to_the_next)
{
    struct frames *f = WITH(200, 10, 150);
    CHECK_EQ(frames_longest_run(f), 139); /* 11 to 149 */
    frames_free(f);
}
TEST(a_run_may_begin_at_the_first_frame_or_end_at_the_last)
{
    struct frames *f = WITH(100, 40, 60);
    CHECK_EQ(frames_longest_run(f), 40); /* 0 to 39 */
    frames_free(f);
    f = WITH(100, 40, 50);
    CHECK_EQ(frames_longest_run(f), 49); /* 51 to 99 */
    frames_free(f);
}
TEST(there_are_exactly_as_many_frames_as_asked_for)
{
    size_t sizes[] = { 1, 7, 8, 9, 31, 32, 33, 63, 64, 65, 127, 128, 129 };
    for (size_t i = 0; i < sizeof sizes / sizeof *sizes; i++) {
        struct frames *f = frames_new(sizes[i]);
        CHECK(f != NULL);
        CHECK_EQ(frames_longest_run(f), sizes[i]);
        CHECK_EQ(claim_all(f, sizes[i]), sizes[i]);
        CHECK_EQ(frames_longest_run(f), 0);
        frames_free(f);
    }
}
/* A plain list of states beside yours, through three thousand steps that are the same every time. */
TEST(after_many_requests_the_longest_run_is_still_right)
{
    enum { COUNT = 150 }; char state[COUNT] = { 0 }; unsigned dice = 7; struct frames *f = WITH(COUNT, 3, 64, 100);
    state[3] = state[64] = state[100] = 'r';
    for (int step = 0; step < 3000; step++) {
        dice = dice * 1103515245u + 12345u; long frame = (long)(dice >> 16) % COUNT;
        if (dice >> 9 & 1) { long got = frames_claim(f); if (got != -1) { CHECK(got >= 0 && got < COUNT); CHECK_EQ(state[got], 0); state[got] = 'c'; } else for (int i = 0; i < COUNT; i++) CHECK(state[i]); }
        else { CHECK_EQ(frames_return(f, frame), state[frame] == 'c'); if (state[frame] == 'c') state[frame] = 0; }
        size_t longest = 0, run = 0; for (int i = 0; i < COUNT; i++) { run = state[i] ? 0 : run + 1; if (run > longest) longest = run; }
        CHECK_EQ(frames_longest_run(f), longest);
    }
    frames_free(f);
}
TEST(a_million_frames_take_bits_and_not_bytes)
{
    long before = heap.bytes; struct frames *f = frames_new(1000000);
    CHECK(f != NULL);
    long bytes = heap.bytes - before;
    CHECK(bytes <= 500000);
    CHECK_EQ(frames_longest_run(f), 1000000);
    frames_free(f);
}
TEST(free_releases_everything)
{
    long before = heap.held; struct frames *f = frames_new(100);
    CHECK(f != NULL);
    for (int i = 0; i < 50; i++) frames_claim(f);
    frames_free(f);
    CHECK_EQ(heap.held, before);
    for (int granted = 0; granted < 4; granted++) {
        heap.grants = granted; /* so many requests succeed, the next one fails */
        f = frames_new(100); heap.grants = -1;
        if (granted == 0) CHECK(f == NULL);
        if (f) frames_free(f);
        CHECK_EQ(heap.held, before);
    }
}
