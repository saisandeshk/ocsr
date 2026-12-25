#include <cstddef>
#include <cstdint>
#include <iostream>
#include <optional>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

/* The latest offset of each key, by increasing key. */
class offsets {
public:
    /* No tower has more than max_height floors. The same seed gives the same towers. */
    explicit offsets(unsigned seed, int max_height = 16)
    {
        (void)seed, (void)max_height;
    }
    offsets(const offsets &) = delete;
    offsets &operator=(const offsets &) = delete;

    /* Adds the key, or replaces its offset. */
    void put(std::string_view key, std::uint64_t offset)
    {
        (void)key, (void)offset;
    }

    std::optional<std::uint64_t> find(std::string_view key) const
    {
        (void)key;
        return {};
    }

    /* Every key from `from` on, with its offset. */
    std::vector<std::pair<std::string, std::uint64_t>> scan(std::string_view from) const
    {
        (void)from;
        return {};
    }

    std::size_t comparisons() const /* of keys, by all calls so far */
    {
        return 0;
    }
};

int main()
{
    offsets list(1);
    list.put("c", 8);
    list.put("a", 16);
    list.put("b", 24);
    list.put("b", 32);
    for (const auto &[key, offset] : list.scan("b"))
        std::cout << key << ' ' << offset << '\n';
}
