#include "check.h"
#include "heap.h"

enum { QUEUE_FULL = 65536, QUEUE_LOW = 32768 };
struct queue;
struct queue *queue_new(void);
void queue_free(struct queue *q);
size_t queue_wants(const struct queue *q);
void queue_put(struct queue *q, const void *bytes, size_t n);
const void *queue_next(const struct queue *q, size_t *n);
void queue_drop(struct queue *q, size_t n);

static char pattern[1 << 20];
static void begin(void) { for (size_t i = 0; i < sizeof pattern; i++) pattern[i] = (char)(i * 7 % 251); }
/* Takes n bytes out, in the pieces that the queue gives, and compares them with these. */
static void take(struct queue *q, const char *want, size_t n)
{
    while (n > 0) {
        size_t piece = 0; const void *bytes = queue_next(q, &piece);
        CHECK(piece > 0);
        if (piece > n) piece = n;
        CHECK_MEM(bytes, want, piece);
        queue_drop(q, piece); want += piece; n -= piece;
    }
}

TEST(bytes_come_out_in_the_order_they_went_in)
{
    struct queue *q = queue_new(); size_t n = 0;
    queue_put(q, "red", 3); queue_put(q, "blue", 4);
    take(q, "redblue", 7);
    queue_next(q, &n);
    CHECK_EQ(n, 0);
    queue_free(q);
}
TEST(after_a_short_write_the_rest_is_still_there)
{
    struct queue *q = queue_new();
    queue_put(q, "redblue", 7);
    queue_drop(q, 2); take(q, "dbl", 3); queue_put(q, "green", 5); take(q, "uegreen", 7);
    queue_free(q);
}
TEST(it_wants_what_is_missing_to_the_limit)
{
    begin(); struct queue *q = queue_new();
    CHECK_EQ(queue_wants(q), QUEUE_FULL);
    queue_put(q, pattern, 1000);
    CHECK_EQ(queue_wants(q), QUEUE_FULL - 1000);
    queue_drop(q, 400);
    CHECK_EQ(queue_wants(q), QUEUE_FULL - 600);
    queue_free(q);
}
TEST(it_pauses_at_the_limit_and_goes_on_only_below_the_low_mark)
{
    begin(); struct queue *q = queue_new();
    queue_put(q, pattern, QUEUE_FULL - 1);
    CHECK_EQ(queue_wants(q), 1);
    queue_put(q, pattern + QUEUE_FULL - 1, 1);
    CHECK_EQ(queue_wants(q), 0);
    take(q, pattern, 1);
    CHECK_EQ(queue_wants(q), 0);
    take(q, pattern + 1, QUEUE_LOW - 1);
    CHECK_EQ(queue_wants(q), 0); /* exactly QUEUE_LOW are left */
    take(q, pattern + QUEUE_LOW, 1);
    CHECK_EQ(queue_wants(q), QUEUE_LOW + 1);
    queue_free(q);
}
TEST(it_does_not_pause_on_the_way_up)
{
    begin(); struct queue *q = queue_new();
    queue_put(q, pattern, QUEUE_LOW + 5000);
    CHECK_EQ(queue_wants(q), QUEUE_LOW - 5000);
    queue_drop(q, 1);
    CHECK_EQ(queue_wants(q), QUEUE_LOW - 4999);
    queue_free(q);
}
TEST(it_pauses_again_the_next_time)
{
    begin(); struct queue *q = queue_new();
    for (int round = 0; round < 5; round++) {
        size_t all = queue_wants(q); CHECK(all > QUEUE_LOW);
        queue_put(q, pattern, all);
        CHECK_EQ(queue_wants(q), 0);
        for (size_t left = QUEUE_FULL, n; left >= QUEUE_LOW; left -= n) { CHECK_EQ(queue_wants(q), 0); n = left - QUEUE_LOW + 1 < 777 ? left - QUEUE_LOW + 1 : 777; queue_drop(q, n); }
        CHECK_EQ(queue_wants(q), QUEUE_FULL - QUEUE_LOW + 1);
    }
    queue_free(q);
}
TEST(a_million_bytes_pass_through_in_odd_pieces)
{
    begin(); struct queue *q = queue_new(); size_t in = 0, out = 0;
    for (unsigned r = 1; out < sizeof pattern; r = r * 1664525 + 1013904223) {
        size_t wants = queue_wants(q), n = r >> 18;
        if (n > wants) n = wants;
        if (n > sizeof pattern - in) n = sizeof pattern - in;
        if (n) queue_put(q, pattern + in, n);
        in += n; n = (r >> 4 & 0x3fff) + 1; if (n > in - out) n = in - out;
        take(q, pattern + out, n); out += n;
    }
    queue_free(q);
}
TEST(the_queue_keeps_a_copy_and_releases_everything)
{
    long held = heap.held; char buffer[8] = "first";
    struct queue *q = queue_new();
    queue_put(q, buffer, 5); memset(buffer, '#', sizeof buffer);
    take(q, "fi", 2);
    queue_put(q, "xyz", 3);
    take(q, "rstx", 4);
    queue_free(q);
    CHECK_EQ(heap.held, held);
    heap_check();
}
