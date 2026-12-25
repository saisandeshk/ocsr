#include "check.h"
#include "heap.h"

enum { FRAME_LIMIT = 65536 };
struct frame { size_t length; unsigned char bytes[]; };
struct decoder;
struct decoder *decoder_new(void (*deliver)(struct frame *f, void *context), void *context);
bool decoder_feed(struct decoder *d, const void *bytes, size_t n);
bool decoder_ended(const struct decoder *d);
void decoder_free(struct decoder *d);

/* Where the messages of the tests are kept until they are looked at. */
struct inbox { struct frame *frames[64]; int count; };
static void keep(struct frame *f, void *context) { struct inbox *in = context; CHECK(f != NULL); if (in->count < 64) in->frames[in->count++] = f; }
static void empty(struct inbox *in) { while (in->count) free(in->frames[--in->count]); }
#define CHECK_FRAME(f, text) do { CHECK_EQ((f)->length, sizeof text - 1); CHECK_MEM((f)->bytes, text, sizeof text - 1); } while (0)
/* Feeds a copy of the bytes that ends where memory ends, and spoils it afterwards. */
static bool feed(struct decoder *d, const char *bytes, size_t n) { char *copy = at_the_edge(bytes, n); bool ok = decoder_feed(d, copy, n); memset(copy, '#', n); return ok; }
#define FEED(d, text) feed(d, text, sizeof text - 1)

TEST(a_frame_that_comes_in_one_piece)
{
    struct inbox in = { 0 }; struct decoder *d = decoder_new(keep, &in);
    CHECK(d != NULL);
    CHECK(FEED(d, "\0\0\0\2Hi"));
    CHECK_EQ(in.count, 1);
    CHECK_FRAME(in.frames[0], "Hi");
    empty(&in); decoder_free(d);
}
TEST(only_the_last_piece_completes_it)
{
    struct inbox in = { 0 }; struct decoder *d = decoder_new(keep, &in);
    CHECK(FEED(d, "\0\0")); CHECK_EQ(in.count, 0);
    CHECK(FEED(d, "\0\2H")); CHECK_EQ(in.count, 0);
    CHECK(FEED(d, "i")); CHECK_EQ(in.count, 1);
    CHECK_FRAME(in.frames[0], "Hi");
    empty(&in); decoder_free(d);
}
TEST(two_frames_in_one_piece)
{
    struct inbox in = { 0 }; struct decoder *d = decoder_new(keep, &in);
    CHECK(FEED(d, "\0\0\0\2Hi\0\0\0\5there"));
    CHECK_EQ(in.count, 2);
    CHECK_FRAME(in.frames[0], "Hi");
    CHECK_FRAME(in.frames[1], "there");
    empty(&in); decoder_free(d);
}
TEST(a_frame_and_the_beginning_of_the_next)
{
    struct inbox in = { 0 }; struct decoder *d = decoder_new(keep, &in);
    CHECK(FEED(d, "\0\0\0\2Hi\0\0")); CHECK_EQ(in.count, 1);
    CHECK(FEED(d, "\0\3you\0")); CHECK_EQ(in.count, 2);
    CHECK_FRAME(in.frames[1], "you");
    empty(&in); decoder_free(d);
}
TEST(an_empty_message_is_complete_with_its_header)
{
    struct inbox in = { 0 }; struct decoder *d = decoder_new(keep, &in);
    CHECK(FEED(d, "\0\0\0\0"));
    CHECK_EQ(in.count, 1);
    CHECK_EQ(in.frames[0]->length, 0);
    CHECK(FEED(d, "\0\0\0\0\0\0\0\1x"));
    CHECK_EQ(in.count, 3);
    CHECK_FRAME(in.frames[2], "x");
    empty(&in); decoder_free(d);
}
TEST(the_same_messages_wherever_the_stream_is_cut)
{
    const char all[] = "\0\0\0\2Hi\0\0\0\0\0\0\0\7a\0b\xff\0\0\1"; size_t n = sizeof all - 1;
    for (size_t first = 0; first <= n; first++) for (size_t second = first; second <= n; second++) {
        struct inbox in = { 0 }; struct decoder *d = decoder_new(keep, &in);
        CHECK(decoder_feed(d, all, first) && decoder_feed(d, all + first, second - first) && decoder_feed(d, all + second, n - second));
        CHECK_EQ(in.count, 3);
        CHECK_FRAME(in.frames[0], "Hi");
        CHECK_FRAME(in.frames[1], "");
        CHECK_FRAME(in.frames[2], "a\0b\xff\0\0\1");
        empty(&in); decoder_free(d);
    }
}
TEST(a_message_outlives_the_next_ones_and_the_decoder)
{
    struct inbox in = { 0 }; struct decoder *d = decoder_new(keep, &in);
    FEED(d, "\0\0\0\5first"); FEED(d, "\0\0\0\6second"); FEED(d, "\0\0\0\5third");
    decoder_free(d);
    CHECK_EQ(in.count, 3);
    CHECK_FRAME(in.frames[0], "first");
    CHECK_FRAME(in.frames[1], "second");
    CHECK_FRAME(in.frames[2], "third");
    empty(&in); heap_check();
}
TEST(two_decoders_do_not_know_each_other)
{
    struct inbox one = { 0 }, two = { 0 }; struct decoder *a = decoder_new(keep, &one), *b = decoder_new(keep, &two);
    FEED(a, "\0\0"); FEED(b, "\0\0\0"); FEED(a, "\0\1"); FEED(b, "\2H"); FEED(a, "x"); FEED(b, "i");
    CHECK_EQ(one.count, 1); CHECK_FRAME(one.frames[0], "x");
    CHECK_EQ(two.count, 1); CHECK_FRAME(two.frames[0], "Hi");
    empty(&one); empty(&two); decoder_free(a); decoder_free(b);
}
TEST(the_longest_message_is_taken)
{
    struct inbox in = { 0 }; struct decoder *d = decoder_new(keep, &in); static char payload[FRAME_LIMIT];
    memset(payload, 'x', sizeof payload); payload[FRAME_LIMIT - 1] = 'z';
    CHECK(FEED(d, "\0\1\0\0"));
    CHECK(decoder_feed(d, payload, FRAME_LIMIT));
    CHECK_EQ(in.count, 1);
    CHECK_EQ(in.frames[0]->length, FRAME_LIMIT);
    CHECK_MEM(in.frames[0]->bytes, payload, FRAME_LIMIT);
    CHECK(decoder_ended(d));
    empty(&in); decoder_free(d);
}
TEST(a_length_over_the_limit_is_refused_before_anything_is_allocated)
{
    const char *headers[] = { "\0\1\0\1", "\1\0\0\0", "\x7f\xff\xff\xff", "\x80\0\0\0", "\xff\xff\xff\xff" };
    for (int i = 0; i < 5; i++) {
        struct inbox in = { 0 }; struct decoder *d = decoder_new(keep, &in); long before = heap.bytes;
        CHECK(FEED(d, "\0\0\0\2Hi"));
        empty(&in);
        heap.grants = 0; /* whoever asks for memory now gets none */
        CHECK(!decoder_feed(d, headers[i], 4));
        heap.grants = -1;
        CHECK_EQ(in.count, 0);
        CHECK(heap.bytes <= before + 1024);
        decoder_free(d);
    }
}
TEST(after_a_refusal_nothing_is_delivered_any_more)
{
    struct inbox in = { 0 }; struct decoder *d = decoder_new(keep, &in);
    CHECK(!FEED(d, "\0\0\0\2Hi\0\2\0\0\0\0\0\2no"));
    CHECK_EQ(in.count, 1);
    CHECK(!FEED(d, "\0\0\0\2no"));
    CHECK_EQ(in.count, 1);
    CHECK(!decoder_ended(d));
    empty(&in); decoder_free(d);
}
TEST(where_the_stream_may_end)
{
    struct inbox in = { 0 }; struct decoder *d = decoder_new(keep, &in);
    CHECK(decoder_ended(d));
    FEED(d, "\0"); CHECK(!decoder_ended(d));
    FEED(d, "\0\0\2"); CHECK(!decoder_ended(d));
    FEED(d, "H"); CHECK(!decoder_ended(d));
    FEED(d, "i"); CHECK(decoder_ended(d));
    FEED(d, "\0\0\0\0"); CHECK(decoder_ended(d));
    empty(&in); decoder_free(d);
}
TEST(half_a_message_is_released_with_the_decoder)
{
    long held = heap.held; struct inbox in = { 0 };
    const char *cut[] = { "\0\0", "\0\0\0\5", "\0\0\0\5hel" }; size_t n[] = { 2, 4, 7 };
    for (int i = 0; i < 3; i++) { struct decoder *d = decoder_new(keep, &in); decoder_feed(d, cut[i], n[i]); decoder_free(d); }
    CHECK_EQ(in.count, 0);
    CHECK_EQ(heap.held, held);
    heap_check();
}
TEST(ten_thousand_streams_of_any_bytes)
{
    /* Lengths are mostly small, so that whole messages, cuts and refusals all happen. */
    uint32_t r = 1; struct inbox in = { 0 }; unsigned char stream[64];
    for (int i = 0; i < 10000; i++) {
        struct decoder *d = decoder_new(keep, &in); bool ok = true;
        for (size_t k = 0; k < sizeof stream; k++) { r = r * 1664525 + 1013904223; stream[k] = r >> 24 > 60 ? 0 : r >> 28; }
        for (size_t at = 0, n; at < sizeof stream; at += n) { n = 1 + stream[at] % 7; if (n > sizeof stream - at) n = sizeof stream - at; bool now = decoder_feed(d, stream + at, n); CHECK(ok || !now); ok = now; }
        size_t used = 0; for (int k = 0; k < in.count; k++) used += 4 + in.frames[k]->length;
        CHECK(used <= sizeof stream);
        if (ok) CHECK_EQ(decoder_ended(d), used == sizeof stream);
        empty(&in); decoder_free(d);
    }
    heap_check();
}

TEST(the_program_prints_each_payload)
{
    struct check_ran r = check_program("\0\0\0\2Hi\0\0\0\5there", 15);
    CHECK_STR(r.out, "Hi\nthere\n");
    CHECK_EQ(r.code, 0);
}
TEST(the_program_tells_when_the_input_is_cut_or_wrong)
{
    struct check_ran r = check_program("\0\0\0\2Hi\0\0\0\5the", 13);
    CHECK_STR(r.out, "Hi\n");
    CHECK_EQ(r.code, 1);
    r = check_program("\0\0\0\2Hi\0\1\0\1there", 15);
    CHECK_STR(r.out, "Hi\n");
    CHECK_EQ(r.code, 1);
    r = check_program("", 0);
    CHECK_STR(r.out, "");
    CHECK_EQ(r.code, 0);
}
