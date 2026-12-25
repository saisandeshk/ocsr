#include <cstddef>
#include <iostream>
#include <numeric>
#include <utility>
#include <vector>

class Groups {
public:
    explicit Groups(std::size_t hosts) : parent(hosts), groups(hosts)
    {
        std::iota(parent.begin(), parent.end(), std::size_t{0}); // everyone represents itself
    }

    bool link(std::size_t a, std::size_t b)
    {
        a = find(a);
        b = find(b);
        if (a == b)
            return false;
        parent[a] = b;
        groups--;
        return true;
    }

    bool connected(std::size_t a, std::size_t b) { return find(a) == find(b); }

    std::size_t count() const { return groups; }

private:
    std::vector<std::size_t> parent;
    std::size_t groups;

    /* The representative of a host's group: the one that is its own parent. */
    std::size_t find(std::size_t host)
    {
        while (parent[host] != host) {
            host = parent[host];
        }
        return host;
    }
};

int main()
{
    Groups g(4);
    const std::pair<std::size_t, std::size_t> links[] = {{0, 1}, {2, 3}, {1, 2}, {0, 1}};
    for (auto [a, b] : links) {
        g.link(a, b);
        std::cout << "ABCD"[a] << "-" << "ABCD"[b] << ": " << g.count() << (g.count() == 1 ? " group\n" : " groups\n");
    }
}
