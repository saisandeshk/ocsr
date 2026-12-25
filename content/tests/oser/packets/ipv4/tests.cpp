#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"

namespace tests { /* so that no name here gets in the way of yours */
typedef std::vector<std::uint8_t> data;
static void seal(data &p) /* sets the checksum */
{
    std::size_t size = std::size_t(p[0] & 15) * 4; p[10] = p[11] = 0; unsigned sum = 0;
    for (std::size_t i = 0; i < size; i += 2) sum += unsigned(p[i] << 8 | p[i + 1]);
    while (sum >> 16) sum = (sum & 0xffff) + (sum >> 16);
    p[10] = std::uint8_t(~sum >> 8); p[11] = std::uint8_t(~sum);
}
/* From 192.0.2.1 to 198.51.100.7, UDP, with this payload and these options. */
static data made(const std::string &payload, data options = {})
{
    std::size_t header = 20 + options.size(), total = header + payload.size();
    data p{ std::uint8_t(0x40 + header / 4), 0, std::uint8_t(total >> 8), std::uint8_t(total), 0, 7, 0, 0, 64, 17, 0, 0, 192, 0, 2, 1, 198, 51, 100, 7 };
    p.insert(p.end(), options.begin(), options.end()); p.insert(p.end(), payload.begin(), payload.end()); seal(p); return p;
}
static data with(data p, std::size_t at, std::uint8_t value) { p[at] = value; seal(p); return p; }
/* Decodes these bytes where nothing may be read behind them. */
static std::optional<packet> at_edge(const data &p, std::size_t size) { return decode(bytes(static_cast<const std::uint8_t *>(at_the_edge(p.data(), size)), size)); }
static std::optional<packet> at_edge(const data &p) { return at_edge(p, p.size()); }
static std::string text(const std::optional<packet> &p) { return p ? std::string(p->payload.begin(), p->payload.end()) : "not valid"; }
static std::string go(const std::vector<route> &routes, address to)
{
    auto hop = next_hop(routes, to); if (!hop) return "nowhere"; char s[80]; snprintf(s, sizeof s, "%u.%u.%u.%u %s", hop->next >> 24, hop->next >> 16 & 255, hop->next >> 8 & 255, hop->next & 255, hop->device.c_str()); return s;
}
static address ip(unsigned a, unsigned b, unsigned c, unsigned d) { return a << 24 | b << 16 | c << 8 | d; }

TEST(the_fields_of_a_header)
{
    auto p = at_edge(made("hello")); CHECK(p.has_value());
    CHECK_EQ(p->source, ip(192, 0, 2, 1)); CHECK_EQ(p->destination, ip(198, 51, 100, 7)); CHECK_EQ(p->protocol, 17); CHECK(!p->fragment); CHECK_EQ(p->missing, 0u);
}
TEST(the_payload_lies_in_the_captured_bytes)
{
    data all = made("hello"); auto p = decode(all); CHECK_EQ(text(p), "hello"); CHECK(p->payload.data() == all.data() + 20);
}
TEST(a_header_that_we_did_not_make)
{
    data real{ 0x45, 0x00, 0x00, 0x73, 0x00, 0x00, 0x40, 0x00, 0x40, 0x11, 0xb8, 0x61, 0xc0, 0xa8, 0x00, 0x01, 0xc0, 0xa8, 0x00, 0xc7 };
    auto p = at_edge(real); CHECK(p.has_value()); CHECK_EQ(p->protocol, 17); CHECK_EQ(p->destination, ip(192, 168, 0, 199)); CHECK_EQ(p->missing, 95u);
}
TEST(a_changed_byte_makes_the_header_not_valid)
{
    data good = made("hello"); for (std::size_t i = 0; i < 20; i++) { data bad = good; bad[i] ^= 0x10; CHECK(!at_edge(bad)); }
}
TEST(the_checksum_does_not_cover_the_payload)
{
    data p = made("hello"); p[20] = 'j'; CHECK_EQ(text(at_edge(p)), "jello");
}
TEST(the_carry_of_the_checksum_can_carry_once_more)
{
    data p{ 0x45, 0, 0, 20, 0xff, 0xff, 0, 0, 0xff, 0xff, 0, 0, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0, 0 };
    for (int low = 0; low < 256; low++) { p[19] = std::uint8_t(low); p[18] = 0xba; seal(p); CHECK(at_edge(p).has_value()); }
}
TEST(options_belong_to_the_header)
{
    data all = made("hello", { 7, 7, 4, 0, 0, 0, 0, 1 }); CHECK_EQ(text(at_edge(all)), "hello");
    all[27] ^= 1; CHECK(!at_edge(all));
    CHECK_EQ(text(at_edge(made("hi", data(40, 1)))), "hi");
}
TEST(another_version_is_not_valid)
{
    CHECK(!at_edge(with(made("hello"), 0, 0x65))); CHECK(!at_edge(with(made("hello"), 0, 0x05)));
}
TEST(a_header_of_less_than_twenty_bytes_is_not_valid)
{
    for (int words = 1; words < 5; words++) CHECK(!at_edge(with(made("hello"), 0, std::uint8_t(0x40 + words)))); data none = made("hello"); none[0] = 0x40; CHECK(!at_edge(none));
}
TEST(a_header_that_was_not_captured_to_its_end_is_not_valid)
{
    data plain = made("hello"), long_one = made("hello", data(12, 1)); for (std::size_t n = 0; n < 20; n++) CHECK(!at_edge(plain, n)); for (std::size_t n = 0; n < 32; n++) CHECK(!at_edge(long_one, n));
    CHECK(at_edge(long_one, 32).has_value());
}
TEST(a_packet_that_is_shorter_than_its_header_is_not_valid)
{
    CHECK(!at_edge(with(made("hello"), 3, 19))); CHECK(!at_edge(with(made("hello", data(8, 1)), 3, 27))); CHECK_EQ(text(at_edge(with(made("hello"), 3, 20))), "");
}
TEST(a_filling_behind_the_packet_is_not_payload)
{
    data all = made("hello"); all.resize(46); auto p = at_edge(all); CHECK(p.has_value()); CHECK_EQ(p->payload.size(), 5u); CHECK_EQ(text(p), "hello"); CHECK_EQ(p->missing, 0u);
}
TEST(a_payload_that_was_captured_in_part)
{
    data all = made(std::string(1000, 'x')); auto p = at_edge(all, 120); CHECK(p.has_value()); CHECK_EQ(p->payload.size(), 100u); CHECK_EQ(p->missing, 900u);
    p = at_edge(all, 20); CHECK(p.has_value()); CHECK_EQ(p->payload.size(), 0u); CHECK_EQ(p->missing, 1000u);
}
TEST(fragments_are_marked)
{
    CHECK(at_edge(with(made("first"), 6, 0x20))->fragment); CHECK(at_edge(with(made("last"), 7, 0x05))->fragment); CHECK(at_edge(with(made("last"), 6, 0x10))->fragment);
}
TEST(do_not_fragment_is_no_fragment)
{
    CHECK(!at_edge(with(made("whole"), 6, 0x40))->fragment);
}

static const std::vector<route> table{ { 0, 0, ip(203, 0, 113, 1), "eth0" }, { ip(192, 0, 2, 0), 24, ip(198, 51, 100, 1), "eth1" } };
TEST(the_longer_prefix_wins_over_the_default)
{
    CHECK_EQ(go(table, ip(192, 0, 2, 7)), "198.51.100.1 eth1"); CHECK_EQ(go({ table[1], table[0] }, ip(192, 0, 2, 7)), "198.51.100.1 eth1");
}
TEST(the_default_takes_all_others)
{
    for (address to : { ip(192, 0, 3, 7), ip(8, 8, 8, 8), ip(255, 255, 255, 255), ip(0, 0, 0, 1) }) CHECK_EQ(go(table, to), "203.0.113.1 eth0");
}
TEST(without_a_match_there_is_no_way)
{
    CHECK_EQ(go({}, ip(192, 0, 2, 7)), "nowhere"); CHECK_EQ(go({ table[1] }, ip(192, 0, 3, 0)), "nowhere"); CHECK_EQ(go({ table[1] }, ip(192, 0, 1, 255)), "nowhere");
}
TEST(on_a_network_at_the_interface_the_packet_goes_to_its_destination)
{
    CHECK_EQ(go({ { ip(10, 0, 0, 0), 8, 0, "lan" }, table[0] }, ip(10, 200, 3, 4)), "10.200.3.4 lan");
}
TEST(a_prefix_can_end_inside_a_byte)
{
    std::vector<route> routes{ { ip(10, 0, 0, 0), 9, ip(1, 1, 1, 1), "a" }, { ip(10, 128, 0, 0), 9, ip(2, 2, 2, 2), "b" }, { ip(10, 128, 0, 192), 27, ip(3, 3, 3, 3), "c" } };
    CHECK_EQ(go(routes, ip(10, 127, 255, 255)), "1.1.1.1 a"); CHECK_EQ(go(routes, ip(10, 128, 0, 191)), "2.2.2.2 b"); CHECK_EQ(go(routes, ip(10, 128, 0, 223)), "3.3.3.3 c"); CHECK_EQ(go(routes, ip(10, 128, 0, 224)), "2.2.2.2 b");
}
TEST(a_route_for_one_address)
{
    std::vector<route> routes{ { ip(192, 0, 2, 0), 31, ip(1, 1, 1, 1), "a" }, { ip(192, 0, 2, 1), 32, ip(2, 2, 2, 2), "b" }, { ip(192, 0, 2, 0), 24, ip(3, 3, 3, 3), "c" } };
    CHECK_EQ(go(routes, ip(192, 0, 2, 1)), "2.2.2.2 b"); CHECK_EQ(go(routes, ip(192, 0, 2, 0)), "1.1.1.1 a"); CHECK_EQ(go(routes, ip(192, 0, 2, 2)), "3.3.3.3 c");
}
TEST(the_order_of_the_table_does_not_matter)
{
    for (int turn = 0; turn < 33; turn++) { std::vector<route> routes; for (int i = 0; i < 33; i++) { int length = (i * 5 + turn) % 33; routes.push_back({ length ? ip(192, 0, 2, 7) & ~0u << (32 - length) : 0, length, address(length + 1), "x" }); } CHECK_EQ(go(routes, ip(192, 0, 2, 7)), "0.0.0.33 x"); CHECK_EQ(go(routes, ip(192, 0, 2, 4)), "0.0.0.31 x"); }
}
}
