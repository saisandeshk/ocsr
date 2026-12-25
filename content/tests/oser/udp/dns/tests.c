#include "check.h"
#include "heap.h"
#include <arpa/inet.h>

enum { NOT_OURS = -1, BROKEN = -2, TRUNCATED = -3, REFUSED = -4 };
size_t dns_question(uint16_t id, const char *name, unsigned char *to, size_t room);
int dns_addresses(const unsigned char *reply, size_t size, uint16_t id, const char *name, struct in_addr *to, int room);

/* The parts of a message, written as strings. */
#define HEAD(flags, questions, answers) "\x12\x34" flags questions answers "\0\0\0\0"
#define DEMO "\4demo\4test\0"
#define ASKS "\0\1\0\1"                       /* type A, class IN */
#define ADDRESS "\0\1\0\1\0\0\0\x3c\0\4"      /* type A, class IN, a minute, 4 bytes */
#define ALIAS "\0\5\0\1\0\0\0\x3c"            /* type CNAME */
#define TO_DEMO "\xc0\x0c"                    /* the name that begins at byte 12 */
#define QUESTION HEAD("\1\0", "\0\1", "\0\0") DEMO ASKS
#define REPLY HEAD("\x81\x80", "\0\1", "\0\1") DEMO ASKS TO_DEMO ADDRESS "\xc0\0\2\x0a"

/* Reads a reply that ends where memory ends, so that nothing behind it can be read. */
static struct in_addr got[8];
static int look(const char *reply, size_t size, const char *name)
{
    memset(got, 0, sizeof got);
    return dns_addresses(at_the_edge(reply, size), size, 0x1234, name, got, 8);
}
#define LOOK(reply) look(reply, sizeof reply - 1, "demo.test")
#define CHECK_ADDRESS(i, text) CHECK_STR(inet_ntoa(got[i]), text)

TEST(the_question_for_demo_test)
{
    unsigned char to[512];
    CHECK_EQ(dns_question(0x1234, "demo.test", to, sizeof to), sizeof QUESTION - 1);
    CHECK_MEM(to, QUESTION, sizeof QUESTION - 1);
}
TEST(names_that_are_not_valid)
{
    unsigned char to[512]; char part[65], name[400] = "";
    memset(part, 'x', 64); part[64] = 0;
    const char *wrong[] = { "", ".", "a..b", ".a", part };
    for (int i = 0; i < 5; i++) CHECK_EQ(dns_question(1, wrong[i], to, sizeof to), 0);
    part[63] = 0;
    CHECK_EQ(dns_question(1, part, to, sizeof to), 12 + 1 + 63 + 1 + 4);
    for (int i = 0; i < 126; i++) strcat(name, "a.");
    strcat(name, "a");
    CHECK_EQ(dns_question(1, name, to, sizeof to), 12 + 253 + 2 + 4); /* 253 bytes */
    strcat(name, "a");
    CHECK_EQ(dns_question(1, name, to, sizeof to), 0);
}
TEST(a_question_that_does_not_fit_is_not_written)
{
    unsigned char to[64]; size_t n = sizeof QUESTION - 1;
    for (size_t room = 0; room < n; room++) {
        memset(to, '#', sizeof to);
        CHECK_EQ(dns_question(0x1234, "demo.test", to, room), 0);
        CHECK_EQ(to[room], '#');
    }
    CHECK_EQ(dns_question(0x1234, "demo.test", to, n), n);
}
TEST(the_address_in_the_prepared_reply)
{
    CHECK_EQ(LOOK(REPLY), 1);
    CHECK_ADDRESS(0, "192.0.2.10");
}
TEST(a_reply_at_an_odd_address)
{
    _Alignas(8) unsigned char room[1 + sizeof REPLY];
    memcpy(room + 1, REPLY, sizeof REPLY);
    CHECK_EQ(dns_addresses(room + 1, sizeof REPLY - 1, 0x1234, "demo.test", got, 8), 1);
    CHECK_ADDRESS(0, "192.0.2.10");
}
TEST(several_addresses_and_little_room)
{
    const char reply[] = HEAD("\x81\x80", "\0\1", "\0\3") DEMO ASKS TO_DEMO ADDRESS "\1\2\3\4" TO_DEMO ADDRESS "\5\6\7\x08" TO_DEMO ADDRESS "\x09\x0a\x0b\x0c";
    CHECK_EQ(LOOK(reply), 3);
    CHECK_ADDRESS(0, "1.2.3.4"); CHECK_ADDRESS(1, "5.6.7.8"); CHECK_ADDRESS(2, "9.10.11.12");
    struct in_addr two[3] = { { 0 }, { 0 }, { 0 } };
    CHECK_EQ(dns_addresses((const unsigned char *)reply, sizeof reply - 1, 0x1234, "demo.test", two, 2), 3);
    CHECK_STR(inet_ntoa(two[1]), "5.6.7.8");
    CHECK_EQ(two[2].s_addr, 0);
}
TEST(the_name_in_an_answer_may_be_written_out)
{
    CHECK_EQ(LOOK(HEAD("\x81\x80", "\0\1", "\0\1") DEMO ASKS DEMO ADDRESS "\xc0\0\2\x0a"), 1);
    CHECK_ADDRESS(0, "192.0.2.10");
}
TEST(an_alias_is_skipped_and_the_address_behind_it_found)
{
    /* demo.test is www.test, whose last part is taken from byte 17. */
    CHECK_EQ(LOOK(HEAD("\x81\x80", "\0\1", "\0\2") DEMO ASKS TO_DEMO ALIAS "\0\6" "\3www\xc0\x11" "\3www\xc0\x11" ADDRESS "\xc0\0\2\x0a"), 1);
    CHECK_ADDRESS(0, "192.0.2.10");
}
TEST(a_reply_without_answers_is_a_reply)
{
    CHECK_EQ(LOOK(HEAD("\x81\x80", "\0\1", "\0\0") DEMO ASKS), 0);
}
TEST(another_id_or_no_reply_at_all_is_not_ours)
{
    char other[] = REPLY; other[1] = 0x35;
    CHECK_EQ(LOOK(other), NOT_OURS);
    CHECK_EQ(LOOK(QUESTION), NOT_OURS);
    CHECK_EQ(LOOK("\x12\x34\x81\x80"), NOT_OURS);
    CHECK_EQ(LOOK(""), NOT_OURS);
}
TEST(our_id_with_another_question_is_not_ours)
{
    CHECK_EQ(look(REPLY, sizeof REPLY - 1, "demo.tess"), NOT_OURS);
    CHECK_EQ(look(REPLY, sizeof REPLY - 1, "demo"), NOT_OURS);
    CHECK_EQ(look(REPLY, sizeof REPLY - 1, "demo.test.org"), NOT_OURS);
    char other[] = REPLY; other[24] = 28; /* asks for IPv6 */
    CHECK_EQ(LOOK(other), NOT_OURS);
}
TEST(capital_letters_make_no_other_name)
{
    CHECK_EQ(look(REPLY, sizeof REPLY - 1, "DEMO.Test"), 1);
}
TEST(what_the_server_says_about_its_reply)
{
    CHECK_EQ(LOOK(HEAD("\x83\x80", "\0\1", "\0\0") DEMO ASKS), TRUNCATED);
    CHECK_EQ(LOOK(HEAD("\x81\x83", "\0\1", "\0\0") DEMO ASKS), REFUSED); /* no such name */
    CHECK_EQ(LOOK(HEAD("\x81\x82", "\0\1", "\0\0") DEMO ASKS), REFUSED);
}
TEST(a_name_that_never_ends)
{
    CHECK_EQ(LOOK(HEAD("\x81\x80", "\0\1", "\0\1") DEMO ASKS "\xc0\x1b" ADDRESS "\xc0\0\2\x0a"), BROKEN); /* points to itself */
    CHECK_EQ(LOOK(HEAD("\x81\x80", "\0\1", "\0\1") DEMO ASKS "\1a\xc0\x1b" ADDRESS "\xc0\0\2\x0a"), BROKEN);
}
TEST(a_name_that_leaves_the_message)
{
    CHECK_EQ(LOOK(HEAD("\x81\x80", "\0\1", "\0\1") DEMO ASKS "\xff\xff" ADDRESS "\xc0\0\2\x0a"), BROKEN);
    CHECK_EQ(LOOK(HEAD("\x81\x80", "\0\1", "\0\1") DEMO ASKS "\x3f" "abc"), BROKEN);
}
TEST(a_reply_cut_off_anywhere_is_broken)
{
    for (size_t n = sizeof (HEAD("", "", "") DEMO ASKS) + 5; n < sizeof REPLY - 1; n++)
        CHECK_EQ(look(REPLY, n, "demo.test"), BROKEN);
}
TEST(lengths_and_counts_that_lie)
{
    CHECK_EQ(LOOK(HEAD("\x81\x80", "\0\1", "\xff\xff") DEMO ASKS TO_DEMO ADDRESS "\xc0\0\2\x0a"), BROKEN);
    CHECK_EQ(LOOK(HEAD("\x81\x80", "\0\1", "\0\1") DEMO ASKS TO_DEMO "\0\1\0\1\0\0\0\x3c\xff\xff" "\xc0\0\2\x0a"), BROKEN);
    CHECK_EQ(LOOK(HEAD("\x81\x80", "\0\1", "\0\1") DEMO ASKS TO_DEMO "\0\1\0\1\0\0\0\x3c\0\3" "\xc0\0\2"), BROKEN); /* an address of 3 bytes */
}
TEST(fifty_thousand_replies_with_wrong_bytes)
{
    /* Whatever they say, nothing outside is read and everything ends. */
    unsigned r = 1; size_t n = sizeof REPLY - 1; unsigned char *reply = at_the_edge(REPLY, n);
    for (int i = 0; i < 50000; i++) {
        memcpy(reply, REPLY, n);
        for (int k = 0; k < 3; k++) { r = r * 1664525 + 1013904223; reply[2 + (r >> 8) % (n - 2)] = r >> 24; }
        int found = dns_addresses(reply, n, 0x1234, "demo.test", got, 8);
        CHECK(found >= REFUSED && found <= 1);
    }
}
