#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"

namespace tests {

using Data = std::vector<std::uint8_t>;

/* Bytes, written as hexadecimal digits with blanks wherever they help. */
static Data hex(std::string_view digits)
{
    Data all;
    std::string two;
    for (char c : digits)
        if (c != ' ' && (two += c).size() == 2) {
            all.push_back(static_cast<std::uint8_t>(std::stoi(two, nullptr, 16)));
            two.clear();
        }
    return all;
}
static Data operator+(Data a, const Data &b)
{
    a.insert(a.end(), b.begin(), b.end());
    return a;
}
/* The same bytes at the end of readable memory: to look at one more is a crash. */
static Bytes at_edge(const Data &d) { return {static_cast<const std::uint8_t *>(at_the_edge(d.data(), d.size())), d.size()}; }

/* A capture file as a machine with this byte order writes it. */
struct File {
    bool high_first;
    Data all;

    explicit File(bool high_first = false, std::uint32_t magic = 0xa1b2c3d4, std::uint32_t link = 1)
        : high_first(high_first)
    {
        for (std::uint32_t n : {magic, high_first ? 0x00020004u : 0x00040002u, 0u, 0u, 65535u, link})
            number(n);
    }
    void number(std::uint32_t n)
    {
        for (int i = 0; i < 4; i++)
            all.push_back(static_cast<std::uint8_t>(n >> 8 * (high_first ? 3 - i : i)));
    }
    /* Appends a frame. `original` is its size on the wire, where that is not what was captured. */
    File &frame(const Data &bytes, std::uint32_t seconds = 0, std::uint32_t micros = 0, std::uint32_t original = 0)
    {
        for (std::uint32_t n : {seconds, micros, std::uint32_t(bytes.size()), original ? original : std::uint32_t(bytes.size())})
            number(n);
        all = all + bytes;
        return *this;
    }
    Capture read() const { return read_capture(at_edge(all)); }
};
static bool refused(const Data &file)
{
    try {
        read_capture(at_edge(file));
    } catch (const std::exception &) {
        return true;
    }
    return false;
}
/* Bytes as they are written in a dump: "02 00 5f". */
static std::string dump(Bytes bytes)
{
    std::string s;
    for (std::uint8_t b : bytes) {
        char two[4];
        snprintf(two, sizeof two, s.empty() ? "%02x" : " %02x", b);
        s += two;
    }
    return s;
}

/*                               to            from          type */
static const Data ASKED = hex("ffffffffffff  020000000001  0806"
                              /* Ethernet, IPv4, 6, 4, request */
                              "0001 0800 06 04 0001"
                              /* 192.0.2.1 asks for 192.0.2.7 */
                              "020000000001 c0000201  000000000000 c0000207");
static const Data ANSWERED = hex("020000000001  020000000007  0806"
                                 "0001 0800 06 04 0002"
                                 "020000000007 c0000207  020000000001 c0000201");
/* A frame with other bytes from number `at` on. */
static Data with(Data frame, std::size_t at, std::string_view digits)
{
    Data bytes = hex(digits);
    std::copy(bytes.begin(), bytes.end(), frame.begin() + static_cast<long>(at));
    return frame;
}

TEST(a_record_has_its_time_and_its_bytes)
{
    Capture c = File().frame(ASKED, 1700000000, 250).read();
    CHECK_EQ(c.records.size(), 1u);
    CHECK_EQ(c.records[0].time, 1700000000000250u);
    CHECK_EQ(c.records[0].original, 42u);
    CHECK_EQ(dump(c.records[0].frame), dump(ASKED));
    CHECK(c.complete);
}
TEST(all_records_come_in_the_order_of_the_file)
{
    Capture c = File().frame(hex("aa")).frame(hex("bbbb"), 1).frame(hex("cccccc"), 2, 999999).read();
    CHECK_EQ(c.records.size(), 3u);
    CHECK_EQ(dump(c.records[0].frame), "aa");
    CHECK_EQ(dump(c.records[1].frame), "bb bb");
    CHECK_EQ(dump(c.records[2].frame), "cc cc cc");
    CHECK_EQ(c.records[2].time, 2999999u);
}
TEST(a_capture_can_be_empty)
{
    Capture c = File().read();
    CHECK_EQ(c.records.size(), 0u);
    CHECK(c.complete);
}
TEST(a_file_can_have_either_byte_order)
{
    Capture c = File(true).frame(ASKED, 5, 7).frame(ANSWERED, 6, 0, 60).read();
    CHECK_EQ(c.records.size(), 2u);
    CHECK_EQ(c.records[0].time, 5000007u);
    CHECK_EQ(dump(c.records[0].frame), dump(ASKED));
    CHECK_EQ(c.records[1].original, 60u);
    CHECK_EQ(dump(c.records[1].frame), dump(ANSWERED));
}
TEST(only_what_was_captured_of_a_frame_is_there)
{
    Capture c = File().frame(hex("0102030405"), 0, 0, 40).frame(hex("060708"), 0, 0, 1500).read();
    CHECK_EQ(c.records.size(), 2u);
    CHECK_EQ(c.records[0].original, 40u);
    CHECK_EQ(dump(c.records[0].frame), "01 02 03 04 05");
    CHECK_EQ(dump(c.records[1].frame), "06 07 08");
    CHECK(c.complete);
}
TEST(wherever_the_file_is_cut_the_records_before_are_there)
{
    Data one = File().frame(ASKED).all, two = File().frame(ASKED).frame(ANSWERED).all;
    for (std::size_t n = one.size(); n <= two.size(); n++) {
        Capture c = read_capture(at_edge(Data(two.begin(), two.begin() + static_cast<long>(n))));
        CHECK_EQ(c.records.size(), n == two.size() ? 2u : 1u);
        CHECK_EQ(c.complete, n == one.size() || n == two.size());
        CHECK_EQ(dump(c.records[0].frame), dump(ASKED));
    }
}
TEST(a_length_that_no_file_could_hold)
{
    for (std::uint32_t length : {0xffffffffu, 0xfffffff0u, 0xffffffd8u, 0xffffffc0u, 0x80000000u, 0x7fffffffu}) {
        File f;
        f.frame(ASKED);
        for (std::uint32_t n : {0u, 0u, length, length})
            f.number(n);
        f.all = f.all + ANSWERED;
        Capture c = f.read();
        CHECK_EQ(c.records.size(), 1u);
        CHECK(!c.complete);
    }
}
TEST(what_is_no_capture_of_ethernet_is_refused)
{
    CHECK(refused({}));
    CHECK(refused(Data(200, 0)));
    CHECK(refused(hex("0a0d0d0a 1c000000 4d3c2b1a 01000000 ffffffff ffffffff 1c000000"))); /* the newer pcapng */
    Data whole = File().all;
    CHECK(refused(Data(whole.begin(), whole.end() - 1)));
    CHECK(refused(File(false, 0xa1b2c3d4, 0).frame(ASKED).all));  /* a loopback device */
    CHECK(refused(File(true, 0xa1b2c3d4, 101).frame(ASKED).all)); /* bare IP packets */
}
TEST(a_request_is_read)
{
    std::optional<Arp> a = read_arp(at_edge(ASKED));
    CHECK(a.has_value());
    CHECK(!a->reply);
    CHECK_EQ(dump(a->sender_mac), "02 00 00 00 00 01");
    CHECK_EQ(a->sender_ip, 0xC0000201);
    CHECK_EQ(dump(a->target_mac), "00 00 00 00 00 00");
    CHECK_EQ(a->target_ip, 0xC0000207);
}
TEST(a_reply_is_read)
{
    std::optional<Arp> a = read_arp(at_edge(ANSWERED));
    CHECK(a.has_value());
    CHECK(a->reply);
    CHECK_EQ(dump(a->sender_mac), "02 00 00 00 00 07");
    CHECK_EQ(a->sender_ip, 0xC0000207);
    CHECK_EQ(dump(a->target_mac), "02 00 00 00 00 01");
    CHECK_EQ(a->target_ip, 0xC0000201);
}
TEST(the_padding_behind_a_message_does_not_matter)
{
    CHECK(read_arp(at_edge(ANSWERED + Data(18, 0))).has_value());
}
TEST(the_message_says_who_answers_and_not_the_frame)
{
    /* Another machine passed this reply on. */
    std::optional<Arp> a = read_arp(at_edge(with(ANSWERED, 6, "0200000000ee")));
    CHECK(a.has_value());
    CHECK_EQ(dump(a->sender_mac), "02 00 00 00 00 07");
}
TEST(other_frames_carry_no_arp_message)
{
    CHECK(!read_arp(at_edge(with(ASKED, 12, "0800")))); /* IPv4 */
    CHECK(!read_arp(at_edge(with(ASKED, 12, "0608"))));
    CHECK(!read_arp(at_edge(with(ASKED, 12, "86dd")))); /* IPv6 */
}
TEST(a_message_about_other_kinds_of_addresses_or_operations_is_none)
{
    CHECK(!read_arp(at_edge(with(ASKED, 14, "0006")))); /* another hardware */
    CHECK(!read_arp(at_edge(with(ASKED, 16, "86dd")))); /* another protocol */
    CHECK(!read_arp(at_edge(with(ASKED, 18, "08"))));
    CHECK(!read_arp(at_edge(with(ASKED, 19, "10"))));
    CHECK(!read_arp(at_edge(with(ASKED, 20, "0000"))));
    CHECK(!read_arp(at_edge(with(ASKED, 20, "0003"))));
    CHECK(!read_arp(at_edge(with(ASKED, 20, "0102"))));
}
TEST(a_message_that_is_cut_off_is_none)
{
    for (std::size_t n = 0; n < ASKED.size(); n++)
        CHECK(!read_arp(at_edge(Data(ASKED.begin(), ASKED.begin() + static_cast<long>(n)))));
}

} // namespace tests
