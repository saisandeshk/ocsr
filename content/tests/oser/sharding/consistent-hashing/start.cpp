#include <cstddef>
#include <cstdint>
#include <iostream>
#include <string>
#include <string_view>
#include <vector>

class Ring {
public:
    /* Puts a token of a shard at a position.
       False when there is a token already: then nothing changes. */
    bool add(std::uint64_t position, const std::string &shard)
    {
        (void)position, (void)shard;
        return false;
    }

    /* The shard of the first token at or above a position, or of the lowest token when none is above.
       Empty when there is no token at all. */
    std::string owner(std::uint64_t position) const
    {
        (void)position;
        return "";
    }
};

/* Where a key lies on the ring: always the same for the same key. */
std::uint64_t place(std::string_view key)
{
    (void)key;
    return 0;
}

/* How many of these positions have one owner in a and another in b. */
std::size_t moved(const Ring &a, const Ring &b, const std::vector<std::uint64_t> &positions)
{
    (void)a, (void)b, (void)positions;
    return 0;
}

int main()
{
    // Tokens at 20 and 80: who owns 12, 35 and 95? And after a token at 50?
}
