#include "check.h"

enum { FRAME_HEADER = 4, FRAME_LIMIT = 65536 };
size_t frame_encode(const void *payload, size_t length, unsigned char *to);

TEST(hi_becomes_six_bytes)
{
    unsigned char frame[6];
    CHECK_EQ(frame_encode("Hi", 2, frame), 6);
    CHECK_MEM(frame, "\x00\x00\x00\x02Hi", 6);
}
TEST(an_empty_payload_has_a_frame_of_four_zeros)
{
    unsigned char frame[4] = "abcd";
    CHECK_EQ(frame_encode("", 0, frame), 4);
    CHECK_MEM(frame, "\x00\x00\x00\x00", 4);
}
TEST(the_most_significant_byte_comes_first)
{
    static unsigned char payload[FRAME_LIMIT], frame[FRAME_HEADER + FRAME_LIMIT];
    CHECK_EQ(frame_encode(payload, 256, frame), 260);
    CHECK_MEM(frame, "\x00\x00\x01\x00", 4);
    CHECK_EQ(frame_encode(payload, 0x1234, frame), 4 + 0x1234);
    CHECK_MEM(frame, "\x00\x00\x12\x34", 4);
}
TEST(a_payload_is_bytes_and_not_text)
{
    unsigned char payload[] = { 'a', 0, 'b', 255, 0 }, frame[9];
    CHECK_EQ(frame_encode(payload, 5, frame), 9);
    CHECK_MEM(frame, "\x00\x00\x00\x05" "a\0b\xff\0", 9);
}
TEST(nothing_is_written_behind_the_frame)
{
    unsigned char frame[16]; memset(frame, '#', sizeof frame);
    frame_encode("Hi", 2, frame);
    CHECK_MEM(frame + 6, "##########", 10);
}
TEST(the_frame_may_begin_at_an_odd_address)
{
    _Alignas(8) unsigned char room[16];
    for (int at = 1; at < 8; at++) {
        CHECK_EQ(frame_encode("Hi", 2, room + at), 6);
        CHECK_MEM(room + at, "\x00\x00\x00\x02Hi", 6);
    }
}
TEST(the_longest_payload_fits_and_one_byte_more_does_not)
{
    static unsigned char payload[FRAME_LIMIT + 1], frame[FRAME_HEADER + FRAME_LIMIT + 1];
    memset(payload, 'x', sizeof payload); memset(frame, '#', sizeof frame);
    CHECK_EQ(frame_encode(payload, FRAME_LIMIT + 1, frame), 0);
    CHECK_MEM(frame, "########", 8); /* nothing was written */
    CHECK_EQ(frame_encode(payload, FRAME_LIMIT, frame), FRAME_HEADER + FRAME_LIMIT);
    CHECK_MEM(frame, "\x00\x01\x00\x00xxxx", 8);
    CHECK_EQ(frame[FRAME_HEADER + FRAME_LIMIT - 1], 'x');
    CHECK_EQ(frame[FRAME_HEADER + FRAME_LIMIT], '#');
}

TEST(the_program_writes_the_frame_of_its_input)
{
    struct check_ran r = check_program("Hi", 2);
    CHECK_EQ(r.size, 6);
    CHECK_MEM(r.out, "\x00\x00\x00\x02Hi", 6);
    CHECK_EQ(r.code, 0);
}
TEST(the_program_with_an_empty_input)
{
    struct check_ran r = check_program("", 0);
    CHECK_EQ(r.size, 4);
    CHECK_MEM(r.out, "\x00\x00\x00\x00", 4);
    CHECK_EQ(r.code, 0);
}
TEST(the_program_takes_line_breaks_and_zeros_as_they_are)
{
    struct check_ran r = check_program("a\n\0\r\n", 5);
    CHECK_EQ(r.size, 9);
    CHECK_MEM(r.out, "\x00\x00\x00\x05" "a\n\0\r\n", 9);
}
TEST(the_program_at_the_limit)
{
    static char in[FRAME_LIMIT + 1]; memset(in, 'x', sizeof in);
    struct check_ran r = check_program(in, FRAME_LIMIT);
    CHECK_EQ(r.size, FRAME_HEADER + FRAME_LIMIT);
    CHECK_MEM(r.out, "\x00\x01\x00\x00xxxx", 8);
    CHECK_EQ(r.code, 0);
    r = check_program(in, FRAME_LIMIT + 1);
    CHECK_EQ(r.size, 0);
    CHECK_EQ(r.code, 1);
}
