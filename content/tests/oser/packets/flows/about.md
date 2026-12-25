The tests are in C++ and use this function and this class.

```cpp
using address = std::uint32_t; /* 192.0.2.7 is 0xc0000207 */
using bytes = std::span<const std::uint8_t>;

enum class outcome { good, incomplete, unknown_protocol };

/* A TCP segment or a UDP datagram. Unless the outcome is good, all else
   is 0. */
struct segment {
    outcome result;
    std::uint16_t source = 0, destination = 0; /* the ports */
    std::size_t begin = 0, end = 0; /* the application's data:
                                       from begin to before end */
};

/* `payload` is what an IPv4 packet with this protocol number carries. */
segment decode(int protocol, bytes payload);

class conversations {
public:
    struct place {
        std::size_t conversation; /* 0 for the first one, then 1, ... */
        bool forward; /* it goes the way of the first packet in it */
    };

    /* Nothing when the packet cannot be decoded. Then it does not count. */
    std::optional<place> add(address source, address destination,
                             int protocol, bytes payload);
    std::size_t size() const; /* how many conversations there are */
};
```

- Protocol 6 is TCP and 17 is UDP.
- `incomplete` is every packet whose header is cut, or says something that cannot be true for these bytes.
- Behind a UDP datagram there can be more bytes. They are not data.
- Checksums are not looked at.
- No packet goes from an address and port to the same address and port.

What `main` prints about each packet is up to you.
