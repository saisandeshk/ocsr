#include <cstddef>
#include <iostream>
#include <vector>

class Groups {
public:
    /* So many hosts, numbered from 0, each in a group of its own. */
    explicit Groups(std::size_t hosts)
    {
        (void)hosts;
    }

    /* A new link between two hosts. True when it made one group out of two. */
    bool link(std::size_t a, std::size_t b)
    {
        (void)a, (void)b;
        return false;
    }

    /* Whether two hosts are in the same group. */
    bool connected(std::size_t a, std::size_t b)
    {
        (void)a, (void)b;
        return false;
    }

    /* How many groups there are now. */
    std::size_t count() const
    {
        return 0;
    }
};

int main()
{
    Groups g(4); // A, B, C and D
    g.link(0, 1);
    g.link(2, 3);
    std::cout << g.count() << " groups\n";
}
