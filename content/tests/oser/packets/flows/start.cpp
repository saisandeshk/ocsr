#include <cstddef>
#include <cstdint>
#include <iostream>
#include <optional>
#include <span>

using address = std::uint32_t; /* 192.0.2.7 is 0xc0000207 */
using bytes = std::span<const std::uint8_t>;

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
    (void)protocol, (void)payload;
    return { outcome::incomplete };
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
        (void)source, (void)destination, (void)protocol, (void)payload;
        return {};
    }

    std::size_t size() const /* how many conversations there are */
    {
        return 0;
    }
};

int main()
{
    conversations all;
    const std::uint8_t question[] = { 0xc7, 0x38, 0, 53, 0, 10, 0, 0, 'h', 'i' };
    all.add(0xc0000201, 0xc0000207, 17, question);
    std::cout << all.size() << " conversations\n";
}
