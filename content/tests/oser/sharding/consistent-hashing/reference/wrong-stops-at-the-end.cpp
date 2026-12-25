#include <cstddef>
#include <cstdint>
#include <iostream>
#include <iterator>
#include <map>
#include <string>
#include <string_view>
#include <vector>

class Ring {
public:
    bool add(std::uint64_t position, const std::string &shard)
    {
        return tokens.emplace(position, shard).second;
    }

    std::string owner(std::uint64_t position) const
    {
        if (tokens.empty())
            return "";
        auto token = tokens.lower_bound(position);
        if (token == tokens.end())
            token = std::prev(token); // the last one takes the rest
        return token->second;
    }

private:
    std::map<std::uint64_t, std::string> tokens;
};

// FNV-1a over the bytes, and then a mix that lets every bit of it reach the high ones, which decide the place.
std::uint64_t place(std::string_view key)
{
    std::uint64_t h = 0xcbf29ce484222325;
    for (unsigned char byte : key)
        h = (h ^ byte) * 0x100000001b3;
    h = (h ^ h >> 33) * 0xff51afd7ed558ccd;
    h = (h ^ h >> 33) * 0xc4ceb9fe1a85ec53;
    return h ^ h >> 33;
}

std::size_t moved(const Ring &a, const Ring &b, const std::vector<std::uint64_t> &positions)
{
    std::size_t n = 0;
    for (std::uint64_t position : positions)
        n += a.owner(position) != b.owner(position);
    return n;
}

int main()
{
    std::vector<std::uint64_t> keys;
    for (int i = 0; i < 10000; i++)
        keys.push_back(place("key " + std::to_string(i)));

    auto ring = [](int shards) {
        Ring r;
        for (int s = 0; s < shards; s++)
            for (int t = 0; t < 100; t++)
                r.add(place("shard " + std::to_string(s) + " token " + std::to_string(t)), "shard " + std::to_string(s));
        return r;
    };
    std::size_t by_remainder = 0;
    for (std::uint64_t key : keys)
        by_remainder += key % 10 != key % 11;
    std::cout << "from 10 to 11 shards, of 10000 keys\n"
              << moved(ring(10), ring(11), keys) << " move on the ring\n"
              << by_remainder << " move when the remainder decides\n";
}
