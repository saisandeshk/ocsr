#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <map>
#include <optional>
#include <span>
#include <utility>

using address = std::uint32_t; /* 192.0.2.7 is 0xc0000207 */
using bytes = std::span<const std::uint8_t>;

/* The number in these few bytes. The protocols send the high byte first. */
static std::uint32_t big(bytes from)
{
    std::uint32_t n = 0;
    for (std::uint8_t byte : from)
        n = n << 8 | byte;
    return n;
}

enum class outcome { good, incomplete, unknown_protocol };

/* A TCP segment or a UDP datagram. Unless the outcome is good, all else is 0. */
struct segment {
    outcome result;
    std::uint16_t source = 0, destination = 0; /* the ports */
    std::size_t begin = 0, end = 0;            /* the application's data: from begin to before end */
};

/* `payload` is what an IPv4 packet with this protocol number carries. */
segment decode(int protocol, bytes payload)
{
    if (protocol != 6 && protocol != 17)
        return { outcome::unknown_protocol };
    const bool tcp = protocol == 6;
    const std::size_t shortest = tcp ? 20 : 8;
    if (payload.size() < shortest)
        return { outcome::incomplete };
    /* TCP says where its header ends and goes on to the end of the packet. UDP says how long all of it is. */
    const std::size_t begin = tcp ? std::size_t(payload[12] >> 4) * 4 : 8;
    const std::size_t end = tcp ? payload.size() : big(payload.subspan(4, 2));
    if (begin < shortest || begin > end || end > payload.size())
        return { outcome::incomplete };
    return { outcome::good, std::uint16_t(big(payload.first(2))), std::uint16_t(big(payload.subspan(2, 2))), begin, end };
}

class conversations {
public:
    struct place {
        std::size_t conversation; /* 0 for the first one, then 1, ... */
        bool forward;             /* it goes the way of the first packet in it */
    };

    /* Nothing when the packet cannot be decoded. Then it does not count. */
    std::optional<place> add(address source, address destination, int protocol, bytes payload)
    {
        const segment s = decode(protocol, payload);
        if (s.result != outcome::good)
            return {};
        const key both{ protocol,
                        { std::min(source, destination), std::min(s.source, s.destination) },
                        { std::max(source, destination), std::max(s.source, s.destination) } };
        const auto &[at, first_one] = *numbers.try_emplace(both, numbers.size(), end_point{ source, s.source }).first;
        return place{ first_one.first, first_one.second == end_point{ source, s.source } };
    }

    std::size_t size() const /* how many conversations there are */
    {
        return numbers.size();
    }

private:
    using end_point = std::pair<address, std::uint16_t>; /* the port belongs to its address */
    struct key {
        int protocol;
        end_point from, to;
        auto operator<=>(const key &) const = default;
    };
    std::map<key, std::pair<std::size_t, end_point>> numbers;
};

int main()
{
    conversations all;
    const std::uint8_t question[] = { 0xc7, 0x38, 0, 53, 0, 10, 0, 0, 'h', 'i' };
    const std::uint8_t answer[] = { 0, 53, 0xc7, 0x38, 0, 10, 0, 0, 'h', 'o' };
    for (auto place : { all.add(0xc0000201, 0xc0000207, 17, question), all.add(0xc0000207, 0xc0000201, 17, answer) })
        std::cout << "conversation " << place->conversation << (place->forward ? " forward\n" : " back\n");
    std::cout << all.size() << " conversations\n";
}
