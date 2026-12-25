#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <optional>
#include <random>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

/* The latest offset of each key, by increasing key: a skip list. Floor 0 links all nodes, and each floor above it
   about half of those below. */
class offsets {
    struct node {
        std::string key;
        std::uint64_t offset;
        std::vector<node *> next; /* on each floor of its tower */
    };

    node head; /* before all keys, with a tower of full height */
    std::minstd_rand random;
    mutable std::size_t compared = 0;

    /* On each floor the last node with a smaller key. Behind the one of floor 0 is the key, or its place. */
    std::vector<const node *> before(std::string_view key) const
    {
        std::vector<const node *> path(head.next.size());
        const node *at = &head;
        for (std::size_t floor = path.size(); floor-- > 0;) {
            while (at->next[floor] && (compared++, at->next[floor]->key < key))
                at = at->next[floor];
            path[floor] = at;
        }
        return path;
    }

    /* The first node whose key is not smaller, or nullptr. */
    const node *from(std::string_view key) const
    {
        return before(key)[0]->next[0];
    }

    bool is(const node *n, std::string_view key) const
    {
        return n && (compared++, n->key == key);
    }

public:
    /* No tower has more than max_height floors. The same seed gives the same towers. */
    explicit offsets(unsigned seed, int max_height = 16)
        : head{ {}, 0, std::vector<node *>(std::size_t(max_height)) }, random(seed)
    {
    }
    offsets(const offsets &) = delete;
    offsets &operator=(const offsets &) = delete;
    ~offsets()
    {
        for (node *n = head.next[0]; n;)
            delete std::exchange(n, n->next[0]);
    }

    /* Adds the key, or replaces its offset. */
    void put(std::string_view key, std::uint64_t offset)
    {
        const std::vector<const node *> path = before(key);
        if (node *old = path[0]->next[0]; is(old, key)) {
            old->offset = offset;
            return;
        }
        std::size_t height = 1;
        while (height < head.next.size() && random() % 2)
            height++;
        node *fresh = new node{ std::string(key), offset, std::vector<node *>(height) };
        for (std::size_t floor = 0; floor < height; floor++) {
            node *left = const_cast<node *>(path[floor]);
            fresh->next[floor] = std::exchange(left->next[floor], fresh);
        }
    }

    std::optional<std::uint64_t> find(std::string_view key) const
    {
        const node *n = from(key);
        if (!is(n, key))
            return {};
        return n->offset;
    }

    /* Every key from `from` on, with its offset. */
    std::vector<std::pair<std::string, std::uint64_t>> scan(std::string_view first) const
    {
        std::vector<std::pair<std::string, std::uint64_t>> all;
        const node *begin = from(first);
        if (is(begin, first))
            begin = begin->next[0];
        for (const node *n = begin; n; n = n->next[0])
            all.emplace_back(n->key, n->offset);
        return all;
    }

    std::size_t comparisons() const /* of keys, by all calls so far */
    {
        return compared;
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

    for (int height : { 1, 16 }) {
        offsets many(1, height);
        for (int i = 0; i < 1000; i++)
            many.put(std::to_string(i * 577 % 1000), std::uint64_t(i));
        std::size_t before = many.comparisons();
        for (int i = 0; i < 1000; i++)
            many.find(std::to_string(i));
        std::cout << "height " << height << ": " << (many.comparisons() - before) / 1000 << " comparisons\n";
    }
}
