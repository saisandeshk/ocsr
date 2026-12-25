#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"
#include <algorithm>
#include <random>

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
/* A packet with the right checksum, whatever else is wrong with it. */
static Data sealed(Data p)
{
    std::size_t header = std::min<std::size_t>((p[0] & 0xf) * 4u, p.size());
    std::uint32_t sum = 0;
    p[10] = p[11] = 0;
    for (std::size_t i = 0; i + 1 < header; i += 2)
        sum += p[i] << 8 | p[i + 1];
    sum = sum % 0xffff ? 0xffff - sum % 0xffff : 0;
    p[10] = static_cast<std::uint8_t>(sum >> 8);
    p[11] = static_cast<std::uint8_t>(sum);
    return p;
}
/* Read at the end of readable memory: to look at one byte more is a crash. */
static std::optional<Ipv4> read(const Data &d)
{
    return read_ipv4({static_cast<const std::uint8_t *>(at_the_edge(d.data(), d.size())), d.size()});
}
static std::string text(Bytes b) { return {b.begin(), b.end()}; }
static std::string dotted(std::optional<std::uint32_t> ip)
{
    if (!ip)
        return "nobody";
    std::string s;
    for (int shift = 24; shift >= 0; shift -= 8)
        s += (s.empty() ? "" : ".") + std::to_string(*ip >> shift & 0xff);
    return s;
}
static std::uint32_t ip(int a, int b, int c, int d) { return std::uint32_t(a) << 24 | std::uint32_t(b << 16 | c << 8 | d); }

/* A packet with 5 bytes of data, "Hello", from 198.51.100.5 to 192.0.2.7. */
static const Data HELLO = sealed(hex("45 00 0019  1c46 4000  40 11 0000  c6336405  c0000207  48656c6c6f"));

/* HELLO with other bytes from number `at` on, and the checksum that belongs to them. */
static Data with(std::size_t at, std::string_view digits)
{
    Data p = HELLO, bytes = hex(digits);
    std::copy(bytes.begin(), bytes.end(), p.begin() + static_cast<long>(at));
    return sealed(p);
}

TEST(a_packet_is_read)
{
    std::optional<Ipv4> p = read(HELLO);
    CHECK(p.has_value());
    CHECK_EQ(p->protocol, 17);
    CHECK_EQ(p->ttl, 64);
    CHECK_EQ(dotted(p->from), "198.51.100.5");
    CHECK_EQ(dotted(p->to), "192.0.2.7");
    CHECK_EQ(text(p->data), "Hello");
    CHECK(!p->fragment);
}
TEST(a_packet_may_carry_nothing)
{
    std::optional<Ipv4> p = read(sealed(hex("4500 0014 0000 0000 0106 0000 01020304 05060708")));
    CHECK(p.has_value());
    CHECK_EQ(p->protocol, 6);
    CHECK_EQ(p->ttl, 1);
    CHECK_EQ(p->data.size(), 0u);
}
TEST(options_belong_to_the_header)
{
    std::optional<Ipv4> p = read(sealed(hex("47 00 0021 0000 0000 40 11 0000 c6336405 c0000207 01010101 94040000 48656c6c6f")));
    CHECK(p.has_value());
    CHECK_EQ(text(p->data), "Hello");
}
TEST(what_ethernet_fills_up_is_no_data)
{
    Data padded = HELLO;
    padded.resize(46);
    std::optional<Ipv4> p = read(padded);
    CHECK(p.has_value());
    CHECK_EQ(p->data.size(), 5u);
    CHECK_EQ(text(p->data), "Hello");
}
TEST(one_changed_bit_in_the_header_is_noticed)
{
    Data options = sealed(hex("46 00 0018 0000 0000 40 11 0000 c6336405 c0000207 01010100"));
    for (const Data &good : {HELLO, options})
        for (std::size_t bit = 0; bit < (good[0] & 0xfu) * 32; bit++) {
            Data bad = good;
            bad[bit / 8] ^= static_cast<std::uint8_t>(0x80 >> bit % 8);
            CHECK(!read(bad));
        }
}
TEST(the_checksum_does_not_cover_the_data)
{
    Data p = HELLO;
    p.back() = '!';
    CHECK(read(p).has_value());
}
TEST(every_right_checksum_is_accepted)
{
    /* To add the carries once can make another carry. */
    for (std::uint32_t id = 0; id < 65536; id++) {
        Data p = HELLO;
        p[4] = static_cast<std::uint8_t>(id >> 8);
        p[5] = static_cast<std::uint8_t>(id);
        p = sealed(p);
        CHECK(read_ipv4(p).has_value());
    }
}
TEST(a_packet_that_is_cut_off_is_refused)
{
    for (std::size_t n = 0; n < HELLO.size(); n++)
        CHECK(!read(Data(HELLO.begin(), HELLO.begin() + static_cast<long>(n))));
}
TEST(another_version_and_impossible_lengths_are_refused)
{
    CHECK(!read(with(0, "65")));   /* version 6 */
    CHECK(!read(with(0, "44")));   /* a header of 16 bytes */
    CHECK(!read(with(0, "40")));   /* and one of none */
    CHECK(!read(with(0, "47")));   /* a header of 28 bytes, and 25 in all */
    CHECK(!read(with(2, "0013"))); /* 19 bytes in all, fewer than the header */
    CHECK(!read(with(2, "0000")));
    CHECK(!read(with(2, "001a"))); /* 26 bytes, and only 25 are there */
    CHECK(!read(with(2, "ffff")));
}
TEST(fragments_are_marked)
{
    auto fragment = [](std::string_view field) {
        std::optional<Ipv4> p = read(with(6, field));
        CHECK(p.has_value());
        return p->fragment;
    };
    CHECK(fragment("2000"));  /* the first: more will come */
    CHECK(fragment("2064"));  /* one in the middle */
    CHECK(fragment("00c8"));  /* the last */
    CHECK(!fragment("4000")); /* "do not divide" */
    CHECK(!fragment("0000"));
}

static const std::uint32_t GATEWAY = ip(198, 51, 100, 1), OTHER = ip(203, 0, 113, 1);

TEST(the_most_specific_route_wins)
{
    std::vector<Route> routes = {{0, 0, OTHER}, {ip(192, 0, 0, 0), 16, OTHER}, {ip(192, 0, 2, 0), 24, GATEWAY}};
    do
        CHECK_EQ(dotted(next_hop(routes, ip(192, 0, 2, 7))), "198.51.100.1");
    while (std::ranges::next_permutation(routes, {}, &Route::bits).found);
}
TEST(on_a_direct_network_the_destination_gets_it_itself)
{
    std::vector<Route> routes = {{0, 0, GATEWAY}, {ip(192, 0, 2, 0), 24, 0}};
    CHECK_EQ(dotted(next_hop(routes, ip(192, 0, 2, 7))), "192.0.2.7");
    CHECK_EQ(dotted(next_hop(routes, ip(192, 0, 3, 7))), "198.51.100.1");
}
TEST(the_default_route_matches_every_destination)
{
    for (std::uint32_t to : {ip(192, 0, 2, 7), ip(10, 0, 0, 1), ip(255, 255, 255, 255), ip(0, 0, 0, 1)})
        CHECK_EQ(dotted(next_hop({{0, 0, GATEWAY}}, to)), "198.51.100.1");
}
TEST(without_a_match_there_is_no_way)
{
    CHECK_EQ(dotted(next_hop({}, ip(192, 0, 2, 7))), "nobody");
    CHECK_EQ(dotted(next_hop({{ip(192, 0, 2, 0), 24, GATEWAY}}, ip(192, 0, 3, 7))), "nobody");
}
TEST(a_prefix_can_end_inside_a_byte)
{
    std::vector<Route> routes = {{ip(172, 16, 0, 0), 12, GATEWAY}};
    CHECK_EQ(dotted(next_hop(routes, ip(172, 16, 0, 0))), "198.51.100.1");
    CHECK_EQ(dotted(next_hop(routes, ip(172, 31, 255, 255))), "198.51.100.1");
    CHECK_EQ(dotted(next_hop(routes, ip(172, 32, 0, 0))), "nobody");
    CHECK_EQ(dotted(next_hop(routes, ip(172, 15, 255, 255))), "nobody");
}
TEST(one_bit_and_all_32_bits)
{
    std::vector<Route> routes = {{ip(128, 0, 0, 0), 1, GATEWAY}, {ip(192, 0, 2, 7), 32, OTHER}};
    CHECK_EQ(dotted(next_hop(routes, ip(192, 0, 2, 7))), "203.0.113.1");
    CHECK_EQ(dotted(next_hop(routes, ip(192, 0, 2, 6))), "198.51.100.1");
    CHECK_EQ(dotted(next_hop(routes, ip(127, 0, 0, 1))), "nobody");
}
/* Every answer is looked up a second time, bit by bit. */
TEST(many_routes_and_destinations_are_right)
{
    std::mt19937 dice(4);
    std::vector<Route> routes;
    for (std::uint32_t i = 1; i <= 200; i++) {
        int bits = static_cast<int>(dice() % 33);
        std::uint32_t network = static_cast<std::uint32_t>(dice()) & 0x07000703; /* few addresses, so that many match */
        for (int b = bits; b < 32; b++)
            network &= ~(std::uint32_t{1} << (31 - b));
        if (std::ranges::none_of(routes, [&](const Route &r) { return r.network == network && r.bits == bits; }))
            routes.push_back({network, bits, i});
    }
    for (int i = 0; i < 2000; i++) {
        std::uint32_t to = static_cast<std::uint32_t>(dice()) & 0x07000703;
        std::optional<std::uint32_t> want;
        int most = -1;
        for (const Route &r : routes) {
            bool same = true;
            for (int b = 0; b < r.bits; b++)
                same = same && (r.network >> (31 - b) & 1) == (to >> (31 - b) & 1);
            if (same && r.bits > most) {
                most = r.bits;
                want = r.gateway;
            }
        }
        CHECK_EQ(dotted(next_hop(routes, to)), dotted(want));
    }
}

} // namespace tests
