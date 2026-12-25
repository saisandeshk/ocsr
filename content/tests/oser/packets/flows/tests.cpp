#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"
#include <string>
#include <vector>

namespace tests { /* so that no name here gets in the way of yours */
typedef std::vector<std::uint8_t> data;
static data tcp(unsigned from, unsigned to, const std::string &text, unsigned words = 5)
{
    data p(words < 5 ? 20 : words * 4, 1); p[0] = std::uint8_t(from >> 8); p[1] = std::uint8_t(from); p[2] = std::uint8_t(to >> 8); p[3] = std::uint8_t(to); p[12] = std::uint8_t(words << 4 | 1); p[13] = 0x18;
    p.insert(p.end(), text.begin(), text.end()); return p;
}
static data udp(unsigned from, unsigned to, const std::string &text, std::size_t length)
{
    data p{ std::uint8_t(from >> 8), std::uint8_t(from), std::uint8_t(to >> 8), std::uint8_t(to), std::uint8_t(length >> 8), std::uint8_t(length), 0, 0 }; p.insert(p.end(), text.begin(), text.end()); return p;
}
static data udp(unsigned from, unsigned to, const std::string &text) { return udp(from, to, text, 8 + text.size()); }
/* Decodes these bytes where nothing may be read behind them. */
static segment at_edge(int protocol, const data &p, std::size_t size) { return decode(protocol, bytes(static_cast<const std::uint8_t *>(at_the_edge(p.data(), size)), size)); }
static segment at_edge(int protocol, const data &p) { return at_edge(protocol, p, p.size()); }
static std::string shown(const segment &s)
{
    if (s.result != outcome::good) return std::string(s.result == outcome::incomplete ? "incomplete" : "unknown protocol") + (s.source || s.destination || s.begin || s.end ? ", but not all else is 0" : "");
    return "port " + std::to_string(s.source) + " to " + std::to_string(s.destination) + ", data from " + std::to_string(s.begin) + " to " + std::to_string(s.end);
}
/* Adds a packet with some data, and says where it belongs. */
static std::string to(conversations &all, address from, unsigned port, address there, unsigned its_port, int protocol = 6)
{
    data p = protocol == 17 ? udp(port, its_port, "x") : tcp(port, its_port, "x"); auto at = all.add(from, there, protocol, p); if (!at) return "nowhere"; return std::to_string(at->conversation) + (at->forward ? " forward" : " back");
}
static const address A = 0xc0000201, B = 0xc0000207, C = 0xc0000209;

TEST(a_udp_datagram)
{
    CHECK_EQ(shown(at_edge(17, udp(51000, 53, "hello"))), "port 51000 to 53, data from 8 to 13"); CHECK_EQ(shown(at_edge(17, udp(65535, 256, ""))), "port 65535 to 256, data from 8 to 8");
}
TEST(a_tcp_segment)
{
    CHECK_EQ(shown(at_edge(6, tcp(51000, 80, "hello"))), "port 51000 to 80, data from 20 to 25"); CHECK_EQ(shown(at_edge(6, tcp(80, 51000, ""))), "port 80 to 51000, data from 20 to 20");
}
TEST(tcp_options_are_not_data)
{
    CHECK_EQ(shown(at_edge(6, tcp(51000, 80, "hello", 8))), "port 51000 to 80, data from 32 to 37"); CHECK_EQ(shown(at_edge(6, tcp(51000, 80, "", 15))), "port 51000 to 80, data from 60 to 60");
}
TEST(bytes_behind_a_udp_datagram_are_not_data)
{
    CHECK_EQ(shown(at_edge(17, udp(51000, 53, "hello and more", 13))), "port 51000 to 53, data from 8 to 13"); CHECK_EQ(shown(at_edge(17, udp(51000, 53, "more", 8))), "port 51000 to 53, data from 8 to 8");
}
TEST(a_udp_datagram_that_should_be_longer_is_incomplete)
{
    CHECK_EQ(shown(at_edge(17, udp(51000, 53, "hello", 14))), "incomplete"); CHECK_EQ(shown(at_edge(17, udp(51000, 53, "hello", 65535))), "incomplete");
}
TEST(a_udp_length_that_has_no_room_for_the_header)
{
    for (std::size_t length = 0; length < 8; length++) CHECK_EQ(shown(at_edge(17, udp(51000, 53, "hello", length))), "incomplete");
}
TEST(a_tcp_header_that_has_no_room_for_itself)
{
    for (unsigned words = 0; words < 5; words++) CHECK_EQ(shown(at_edge(6, tcp(51000, 80, "hello and a lot more", words))), "incomplete");
}
TEST(a_header_that_is_cut)
{
    data u = udp(51000, 53, "", 8), t = tcp(51000, 80, "", 8); for (std::size_t n = 0; n < 8; n++) CHECK_EQ(shown(at_edge(17, u, n)), "incomplete"); for (std::size_t n = 0; n < 32; n++) CHECK_EQ(shown(at_edge(6, t, n)), "incomplete");
}
TEST(other_protocols_have_no_ports)
{
    for (int protocol : { 1, 0, 2, 47, 58, 255 }) { CHECK_EQ(shown(at_edge(protocol, tcp(51000, 80, "hello"))), "unknown protocol"); CHECK_EQ(shown(at_edge(protocol, {})), "unknown protocol"); }
}

TEST(a_request_and_its_reply_are_one_conversation)
{
    conversations all; CHECK_EQ(all.size(), 0u); CHECK_EQ(to(all, A, 51000, B, 80), "0 forward"); CHECK_EQ(to(all, B, 80, A, 51000), "0 back"); CHECK_EQ(to(all, A, 51000, B, 80), "0 forward"); CHECK_EQ(all.size(), 1u);
}
TEST(forward_is_the_way_of_the_first_packet_whoever_sent_it)
{
    conversations all; CHECK_EQ(to(all, B, 80, A, 51000), "0 forward"); CHECK_EQ(to(all, A, 51000, B, 80), "0 back"); CHECK_EQ(to(all, C, 9, A, 51000), "1 forward"); CHECK_EQ(to(all, A, 51000, C, 9), "1 back");
}
TEST(two_connections_to_one_port)
{
    conversations all; CHECK_EQ(to(all, A, 51000, B, 80), "0 forward"); CHECK_EQ(to(all, A, 51001, B, 80), "1 forward"); CHECK_EQ(to(all, C, 51000, B, 80), "2 forward");
    CHECK_EQ(to(all, B, 80, A, 51001), "1 back"); CHECK_EQ(to(all, B, 80, C, 51000), "2 back"); CHECK_EQ(to(all, B, 80, A, 51000), "0 back"); CHECK_EQ(all.size(), 3u);
}
TEST(the_same_addresses_with_the_ports_exchanged)
{
    conversations all; CHECK_EQ(to(all, A, 1000, B, 2000), "0 forward"); CHECK_EQ(to(all, A, 2000, B, 1000), "1 forward"); CHECK_EQ(to(all, B, 1000, A, 2000), "1 back"); CHECK_EQ(to(all, B, 2000, A, 1000), "0 back");
}
TEST(both_sides_can_use_the_same_port)
{
    conversations all; CHECK_EQ(to(all, B, 123, A, 123, 17), "0 forward"); CHECK_EQ(to(all, A, 123, B, 123, 17), "0 back");
}
TEST(both_ends_can_be_on_one_host)
{
    conversations all; CHECK_EQ(to(all, A, 51000, A, 80), "0 forward"); CHECK_EQ(to(all, A, 80, A, 51000), "0 back");
}
TEST(tcp_and_udp_between_the_same_ports_are_two_conversations)
{
    conversations all; CHECK_EQ(to(all, A, 51000, B, 53, 17), "0 forward"); CHECK_EQ(to(all, A, 51000, B, 53, 6), "1 forward"); CHECK_EQ(to(all, B, 53, A, 51000, 17), "0 back"); CHECK_EQ(to(all, B, 53, A, 51000, 6), "1 back");
}
TEST(what_cannot_be_decoded_does_not_count)
{
    conversations all; CHECK(!all.add(A, B, 1, tcp(8, 0, ""))); CHECK(!all.add(A, B, 17, udp(51000, 53, "", 9))); CHECK(!all.add(A, B, 6, {})); CHECK_EQ(all.size(), 0u); CHECK_EQ(to(all, A, 51000, B, 80), "0 forward");
}
TEST(many_conversations)
{
    conversations all; for (unsigned i = 0; i < 20000; i++) CHECK_EQ(to(all, A + i % 100, 1024 + i, B + 1000, 80), std::to_string(i) + " forward");
    for (unsigned i = 0; i < 20000; i += 7) CHECK_EQ(to(all, B + 1000, 80, A + i % 100, 1024 + i), std::to_string(i) + " back"); CHECK_EQ(all.size(), 20000u);
}
}
