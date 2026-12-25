#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"
#include <string>
#include <vector>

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
/* What was found, in words: "tcp 51000 80 [Hello]". Read at the end of readable memory: one byte more is a crash. */
static std::string found(int protocol, const Data &packet)
{
    Transport t = read_transport(protocol, {static_cast<const std::uint8_t *>(at_the_edge(packet.data(), packet.size())), packet.size()});
    if (t.kind == Transport::Unknown)
        return "unknown";
    if (t.kind == Transport::Broken)
        return "broken";
    std::string data(t.data.begin(), t.data.end());
    return (t.kind == Transport::Tcp ? "tcp " : "udp ") + std::to_string(t.from) + " " + std::to_string(t.to) + " [" + data + "]";
}
static std::string found(int protocol, std::string_view digits) { return found(protocol, hex(digits)); }

/* TCP from 51000 to 80. What stands for `offset` says how long the header is. */
static std::string tcp(std::string offset, std::string rest = "")
{
    return found(6, "c738 0050 000003e8 00000000 " + offset + " 18 ffff 0000 0000 " + rest);
}
/* UDP from 40000 to 53 that says it is so long. */
static std::string udp(std::string length, std::string rest = "") { return found(17, "9c40 0035 " + length + " 0000 " + rest); }

TEST(a_datagram_of_udp)
{
    CHECK_EQ(udp("000d", "48656c6c6f"), "udp 40000 53 [Hello]");
    CHECK_EQ(udp("0008"), "udp 40000 53 []");
}
TEST(what_lies_behind_the_length_of_udp_is_no_data)
{
    CHECK_EQ(udp("000a", "48656c6c6f"), "udp 40000 53 [He]");
    CHECK_EQ(udp("0008", "000000000000"), "udp 40000 53 []");
}
TEST(a_segment_of_tcp)
{
    CHECK_EQ(tcp("50", "48656c6c6f"), "tcp 51000 80 [Hello]");
    CHECK_EQ(tcp("50"), "tcp 51000 80 []");
}
TEST(the_options_of_tcp_are_no_data)
{
    CHECK_EQ(tcp("80", "0101080a 00000001 00000002 48656c6c6f"), "tcp 51000 80 [Hello]");
    CHECK_EQ(tcp("60", "020405b4"), "tcp 51000 80 []");
}
TEST(only_half_of_the_byte_is_the_length_of_the_header)
{
    CHECK_EQ(tcp("51", "48656c6c6f"), "tcp 51000 80 [Hello]");
    CHECK_EQ(tcp("6f", "01010101 48656c6c6f"), "tcp 51000 80 [Hello]");
}
TEST(other_protocols_are_unknown_and_not_broken)
{
    CHECK_EQ(found(1, "0800 f7ff 0000 0000"), "unknown"); /* ICMP */
    CHECK_EQ(found(132, "c738 0050 00000000 00000000"), "unknown");
    CHECK_EQ(found(1, ""), "unknown");
    CHECK_EQ(found(255, "c738"), "unknown");
}
TEST(half_a_header_is_broken)
{
    Data segment = hex("c738 0050 000003e8 00000000 50 18 ffff 0000 0000"), datagram = hex("9c40 0035 0008 0000");
    for (std::size_t n = 0; n < segment.size(); n++)
        CHECK_EQ(found(6, Data(segment.begin(), segment.begin() + static_cast<long>(n))), "broken");
    for (std::size_t n = 0; n < datagram.size(); n++)
        CHECK_EQ(found(17, Data(datagram.begin(), datagram.begin() + static_cast<long>(n))), "broken");
}
TEST(impossible_lengths_are_broken)
{
    CHECK_EQ(udp("0007", "48656c6c6f"), "broken"); /* less than its own header */
    CHECK_EQ(udp("0000", "48656c6c6f"), "broken");
    CHECK_EQ(udp("000e", "48656c6c6f"), "broken"); /* a byte more than there is */
    CHECK_EQ(udp("ffff", "48656c6c6f"), "broken");
    CHECK_EQ(tcp("40", "48656c6c6f"), "broken");
    CHECK_EQ(tcp("00", "48656c6c6f"), "broken");
    CHECK_EQ(tcp("60", "010101"), "broken");
    CHECK_EQ(tcp("f0"), "broken");
}

constexpr int TCP = 6, UDP = 17;
constexpr std::uint32_t ANA = 0xC000020A, BEN = 0xC000020B, SERVER = 0xCB007107;

/* Where the packet went: "0" or "0 back". */
static std::string place(Flows &f, int protocol, Endpoint from, Endpoint to)
{
    Place p = f.add(protocol, from, to);
    return std::to_string(p.flow) + (p.back ? " back" : "");
}

TEST(a_request_and_its_reply_are_one_conversation)
{
    Flows f;
    CHECK_EQ(place(f, TCP, {ANA, 51000}, {SERVER, 80}), "0");
    CHECK_EQ(place(f, TCP, {SERVER, 80}, {ANA, 51000}), "0 back");
    CHECK_EQ(place(f, TCP, {ANA, 51000}, {SERVER, 80}), "0");
}
TEST(the_direction_is_that_of_the_first_packet)
{
    Flows f; /* the server comes first here: the capture began too late */
    CHECK_EQ(place(f, TCP, {SERVER, 80}, {ANA, 51000}), "0");
    CHECK_EQ(place(f, TCP, {ANA, 51000}, {SERVER, 80}), "0 back");
}
TEST(two_connections_of_one_client_are_two_conversations)
{
    Flows f;
    CHECK_EQ(place(f, TCP, {ANA, 51000}, {SERVER, 80}), "0");
    CHECK_EQ(place(f, TCP, {ANA, 51001}, {SERVER, 80}), "1");
    CHECK_EQ(place(f, TCP, {SERVER, 80}, {ANA, 51001}), "1 back");
    CHECK_EQ(place(f, TCP, {SERVER, 80}, {ANA, 51000}), "0 back");
}
TEST(two_clients_with_the_same_port_are_two_conversations)
{
    Flows f;
    CHECK_EQ(place(f, TCP, {ANA, 51000}, {SERVER, 80}), "0");
    CHECK_EQ(place(f, TCP, {BEN, 51000}, {SERVER, 80}), "1");
    CHECK_EQ(place(f, TCP, {SERVER, 80}, {BEN, 51000}), "1 back");
}
TEST(tcp_and_udp_never_share_a_conversation)
{
    Flows f;
    CHECK_EQ(place(f, UDP, {ANA, 51000}, {SERVER, 53}), "0");
    CHECK_EQ(place(f, TCP, {ANA, 51000}, {SERVER, 53}), "1");
    CHECK_EQ(place(f, UDP, {SERVER, 53}, {ANA, 51000}), "0 back");
}
TEST(a_port_belongs_to_its_address)
{
    Flows f; /* the same addresses and the same ports, but the other way around */
    CHECK_EQ(place(f, TCP, {ANA, 51000}, {SERVER, 80}), "0");
    CHECK_EQ(place(f, TCP, {ANA, 80}, {SERVER, 51000}), "1");
    CHECK_EQ(place(f, TCP, {SERVER, 51000}, {ANA, 80}), "1 back");
}
TEST(both_ends_can_have_the_same_port_or_the_same_address)
{
    Flows f;
    CHECK_EQ(place(f, UDP, {ANA, 5353}, {BEN, 5353}), "0");
    CHECK_EQ(place(f, UDP, {BEN, 5353}, {ANA, 5353}), "0 back");
    CHECK_EQ(place(f, TCP, {ANA, 80}, {ANA, 51000}), "1");
    CHECK_EQ(place(f, TCP, {ANA, 51000}, {ANA, 80}), "1 back");
}
TEST_WITHIN(many_conversations_are_found_quickly, 2)
{
    Flows f;
    for (int round = 0; round < 2; round++)
        for (std::uint32_t i = 0; i < 50000; i++) {
            Endpoint client{ANA + i / 1000, static_cast<std::uint16_t>(20000 + i % 1000)}, server{SERVER, 80};
            Place p = round ? f.add(TCP, server, client) : f.add(TCP, client, server);
            CHECK_EQ(p.flow, i);
            CHECK_EQ(p.back, round == 1);
        }
}

} // namespace tests
