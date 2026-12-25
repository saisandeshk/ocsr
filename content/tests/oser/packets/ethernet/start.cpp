#include <array>
#include <cstdint>
#include <iostream>
#include <optional>
#include <span>
#include <stdexcept>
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

/* Reads a whole file.
   Throws std::runtime_error when it is not a classic pcap file of Ethernet frames. */
Capture read_capture(Bytes file)
{
    (void)file;
    return {};
}

struct Arp {
    bool reply; /* otherwise it is a request */
    std::array<std::uint8_t, 6> sender_mac, target_mac;
    std::uint32_t sender_ip, target_ip;
};

/* The ARP message that a frame carries, or nothing. */
std::optional<Arp> read_arp(Bytes frame)
{
    (void)frame;
    return std::nullopt;
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        std::cerr << "usage: ethernet file\n";
        return 2;
    }
    (void)argv;
    /* Print who asks for which address, and who answers. */
    return 0;
}
