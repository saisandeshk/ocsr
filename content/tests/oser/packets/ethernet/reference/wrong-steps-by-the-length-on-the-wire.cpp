#include <algorithm>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <format>
#include <fstream>
#include <iostream>
#include <iterator>
#include <optional>
#include <ranges>
#include <span>
#include <stdexcept>
#include <string>
#include <vector>

using bytes = std::span<const std::uint8_t>;

/* The number in these few bytes. The protocols send the high byte first. */
static std::uint32_t big(bytes from)
{
    std::uint32_t n = 0;
    for (std::uint8_t byte : from)
        n = n << 8 | byte;
    return n;
}

/* The records of a classic capture file with Ethernet frames, one after the other. */
class capture {
    std::vector<std::uint8_t> file;
    std::size_t at = 24; /* behind the header of the file */
    bool high_first = false;

    std::uint32_t number(std::size_t from) const /* in the byte order of the file */
    {
        const std::uint32_t n = big(bytes(file).subspan(from, 4));
        return high_first ? n : std::byteswap(n);
    }

public:
    struct record {
        std::uint32_t seconds, micros;
        bytes frame; /* what was captured of it */
    };

    explicit capture(const char *path)
    {
        std::ifstream in(path, std::ios::binary);
        file.assign(std::istreambuf_iterator<char>(in), {});
        if (!in.good() && !in.eof())
            throw std::runtime_error("cannot be read");
        if (file.size() < at)
            throw std::runtime_error("is too short for a capture");
        high_first = big(bytes(file).first(4)) == 0xa1b2c3d4;
        if (number(0) != 0xa1b2c3d4)
            throw std::runtime_error("is not a classic capture with microseconds");
        if (number(20) != 1)
            throw std::runtime_error("does not hold Ethernet frames");
    }

    /* Nothing at the end of the file, and also when the next record is cut: then `cut` says so. */
    std::optional<record> next()
    {
        if (file.size() - at < 16 || file.size() - at - 16 < number(at + 12))
            return {};
        const record r{ number(at), number(at + 4), bytes(file).subspan(at + 16, number(at + 12)) };
        at += 16 + r.frame.size();
        return r;
    }
    bool cut() const
    {
        return at < file.size();
    }
};

static std::string ip(std::uint32_t address)
{
    return std::format("{}.{}.{}.{}", address >> 24, address >> 16 & 0xff, address >> 8 & 0xff, address & 0xff);
}

static std::string mac(bytes address)
{
    return std::format("{:02x}:{:02x}:{:02x}:{:02x}:{:02x}:{:02x}", address[0], address[1], address[2], address[3],
                       address[4], address[5]);
}

struct request {
    int number;
    std::uint32_t from, about;
};

/* What there is to say about a frame, or nothing when it carries no ARP. */
static std::optional<std::string> describe(bytes frame, int number, std::vector<request> &requests)
{
    if (frame.size() < 14)
        return "incomplete";
    if (big(frame.subspan(12, 2)) != 0x0806)
        return {};
    const bytes arp = frame.subspan(14);
    if (arp.size() < 28)
        return "incomplete";
    const std::uint32_t operation = big(arp.subspan(6, 2));
    /* Ethernet and IPv4 addresses, which have 6 and 4 bytes. Without that the others do not lie where we look. */
    if (big(arp.first(4)) != 0x00010800 || big(arp.subspan(4, 2)) != 0x0604 || operation < 1 || operation > 2)
        return "other ARP";

    const bytes hardware = arp.subspan(8, 6);
    const std::uint32_t sender = big(arp.subspan(14, 4)), target = big(arp.subspan(24, 4));
    if (operation == 1) {
        requests.push_back({ number, sender, target });
        return std::format("who has {}, tell {} at {}", ip(target), ip(sender), mac(hardware));
    }
    auto last_first = requests | std::views::reverse;
    auto asked = std::ranges::find_if(last_first, [&](const request &r) { return r.about == sender && r.from == target; });
    return std::format("{} is at {}, answer to {}", ip(sender), mac(hardware),
                       asked == last_first.end() ? "nothing" : std::to_string(asked->number));
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        std::cerr << "usage: ethernet CAPTURE\n";
        return 2;
    }
    try {
        capture file(argv[1]);
        std::vector<request> requests;
        for (int number = 1; auto record = file.next(); number++)
            if (auto text = describe(record->frame, number, requests))
                std::cout << std::format("{} {}.{:06} {}\n", number, record->seconds, record->micros, *text);
        if (file.cut()) {
            std::cerr << argv[1] << " ends inside a record\n";
            return 1;
        }
        return 0;
    } catch (const std::exception &e) {
        std::cerr << argv[1] << ' ' << e.what() << '\n';
        return 2;
    }
}
