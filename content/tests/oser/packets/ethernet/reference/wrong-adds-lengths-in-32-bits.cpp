#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <exception>
#include <fstream>
#include <iostream>
#include <iterator>
#include <optional>
#include <span>
#include <stdexcept>
#include <string>
#include <vector>

using Bytes = std::span<const std::uint8_t>;

struct Record {
    std::uint64_t time;     /* in microseconds */
    std::uint32_t original; /* the size of the frame on the wire */
    Bytes frame;            /* what was captured of it: a view of the file */
};
struct Capture {
    std::vector<Record> records;
    bool complete; /* false when the file ends inside a record */
};

// The number in some bytes, the high byte first. The caller has made sure that they are there.
static std::uint32_t big(Bytes from)
{
    std::uint32_t n = 0;
    for (std::uint8_t byte : from)
        n = n << 8 | byte;
    return n;
}

static std::uint32_t little(Bytes from)
{
    std::uint32_t n = 0;
    for (std::size_t i = from.size(); i-- > 0;)
        n = n << 8 | from[i];
    return n;
}

Capture read_capture(Bytes file)
{
    constexpr std::uint32_t magic = 0xa1b2c3d4, ethernet = 1;
    constexpr std::size_t file_header = 24, record_header = 16;

    if (file.size() < file_header)
        throw std::runtime_error("too short for a capture");
    // The machine that wrote the file used its own byte order for the headers. The magic number tells which.
    auto number = big(file.first(4)) == magic ? big : little;
    if (number(file.first(4)) != magic)
        throw std::runtime_error("not a classic pcap file");
    if (number(file.subspan(20, 4)) != ethernet)
        throw std::runtime_error("not a capture of Ethernet frames");

    Capture all{{}, true};
    std::uint32_t at = file_header;
    while (at < file.size()) {
        if (at + record_header > file.size()) {
            all.complete = false;
            break;
        }
        Bytes rest = file.subspan(at);
        std::uint32_t seconds = number(rest.first(4)), micros = number(rest.subspan(4, 4));
        std::uint32_t captured = number(rest.subspan(8, 4)), original = number(rest.subspan(12, 4));
        at += record_header;
        if (at + captured > file.size()) {
            all.complete = false;
            break;
        }
        all.records.push_back({seconds * std::uint64_t{1000000} + micros, original, file.subspan(at, captured)});
        at += captured;
    }
    return all;
}

struct Arp {
    bool reply; /* otherwise it is a request */
    std::array<std::uint8_t, 6> sender_mac, target_mac;
    std::uint32_t sender_ip, target_ip;
};

static std::array<std::uint8_t, 6> mac(Bytes from)
{
    std::array<std::uint8_t, 6> all;
    std::ranges::copy(from, all.begin());
    return all;
}

std::optional<Arp> read_arp(Bytes frame)
{
    constexpr std::size_t header = 14, message = 28;
    if (frame.size() < header + message || big(frame.subspan(12, 2)) != 0x0806)
        return std::nullopt;
    Bytes arp = frame.subspan(header, message);
    // Ethernet and IPv4, with addresses of 6 and 4 bytes: only then the rest lies where we look.
    if (big(arp.first(4)) != 0x00010800 || arp[4] != 6 || arp[5] != 4)
        return std::nullopt;
    std::uint32_t operation = big(arp.subspan(6, 2));
    if (operation != 1 && operation != 2)
        return std::nullopt;
    return Arp{
        .reply = operation == 2,
        .sender_mac = mac(arp.subspan(8, 6)),
        .target_mac = mac(arp.subspan(18, 6)),
        .sender_ip = big(arp.subspan(14, 4)),
        .target_ip = big(arp.subspan(24, 4)),
    };
}

static std::string text(std::uint32_t ip)
{
    std::string s;
    for (int shift = 24; shift >= 0; shift -= 8)
        s += (s.empty() ? "" : ".") + std::to_string(ip >> shift & 0xff);
    return s;
}

static std::string text(const std::array<std::uint8_t, 6> &mac)
{
    char s[18];
    std::snprintf(s, sizeof s, "%02x:%02x:%02x:%02x:%02x:%02x", mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
    return s;
}

/* One host wants to know the hardware address of another. */
struct Question {
    std::uint32_t asker, wanted;
    bool answered;
};

static void print(const Capture &capture)
{
    std::vector<Question> questions;
    auto asked = [&](std::uint32_t asker, std::uint32_t wanted) {
        return std::ranges::find_if(questions,
                                    [&](const Question &q) { return q.asker == asker && q.wanted == wanted; });
    };
    for (const Record &r : capture.records) {
        std::optional<Arp> arp = read_arp(r.frame);
        if (!arp)
            continue;
        if (!arp->reply) {
            std::cout << text(arp->sender_ip) << " asks for " << text(arp->target_ip) << "\n";
            if (asked(arp->sender_ip, arp->target_ip) == questions.end())
                questions.push_back({arp->sender_ip, arp->target_ip, false});
        } else {
            std::cout << text(arp->sender_ip) << " is at " << text(arp->sender_mac) << "\n";
            if (auto q = asked(arp->target_ip, arp->sender_ip); q != questions.end())
                q->answered = true;
        }
    }
    for (const Question &q : questions)
        if (!q.answered)
            std::cout << "no answer to " << text(q.asker) << " from " << text(q.wanted) << "\n";
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        std::cerr << "usage: ethernet file\n";
        return 2;
    }
    std::ifstream in(argv[1], std::ios::binary);
    if (!in) {
        std::cerr << argv[1] << ": cannot be opened\n";
        return 1;
    }
    std::vector<std::uint8_t> file{std::istreambuf_iterator<char>(in), {}};
    try {
        Capture capture = read_capture(file);
        print(capture);
        if (!capture.complete) {
            std::cerr << argv[1] << ": the last record is not complete\n";
            return 1;
        }
    } catch (const std::exception &e) {
        std::cerr << argv[1] << ": " << e.what() << "\n";
        return 1;
    }
    return 0;
}
