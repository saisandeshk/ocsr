#include <cstddef>
#include <iostream>
#include <numeric>
#include <sstream>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

/* Disjoint sets of the numbers from 0 to n-1. Each set is a tree, and its root stands for it. */
class sets {
    std::vector<std::size_t> parent, size; /* the parent of a root is the root itself, and its size that of the set */
    std::size_t count;

    std::size_t root(std::size_t i)
    {
        while (parent[i] != i)
            i = parent[i] = parent[parent[i]]; /* the next one will have half of the way */
        return i;
    }

public:
    explicit sets(std::size_t n) : parent(n), size(n, 1), count(n)
    {
        std::iota(parent.begin(), parent.end(), std::size_t{ 0 });
    }

    void join(std::size_t a, std::size_t b)
    {
        a = root(a);
        b = root(b);
        if (a == b) {
            count--;
            return;
        }
        if (size[a] < size[b])
            std::swap(a, b);
        parent[b] = a; /* the smaller tree under the larger one, so that no tree is deeper than log2(n) */
        size[a] += size[b];
        count--;
    }

    bool same(std::size_t a, std::size_t b)
    {
        return root(a) == root(b);
    }

    std::size_t how_many() const
    {
        return count;
    }
};

int main()
{
    std::ios::sync_with_stdio(false);
    std::string line;
    std::getline(std::cin, line);
    std::istringstream hosts(line);
    std::unordered_map<std::string, std::size_t> numbers;
    for (std::string name; hosts >> name;)
        numbers.try_emplace(name, numbers.size());

    sets groups(numbers.size());
    for (std::string command, one, other; std::cin >> command >> one >> other;) {
        const std::size_t a = numbers.at(one), b = numbers.at(other);
        if (command == "link") {
            groups.join(a, b);
            std::cout << groups.how_many() << '\n';
        } else {
            std::cout << (groups.same(a, b) ? "yes\n" : "no\n");
        }
    }
}
