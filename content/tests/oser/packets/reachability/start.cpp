#include <iostream>
#include <string>
#include <vector>

class Network {
public:
    /* A host without links. Nothing changes when it is known already. */
    void add_host(const std::string &name)
    {
        (void)name;
    }

    /* A link in both directions. The hosts are added when they are new. */
    void add_link(const std::string &a, const std::string &b)
    {
        (void)a, (void)b;
    }

    /* Every host that can be reached from this one, itself included, each of them once. */
    std::vector<std::string> reachable(const std::string &from) const
    {
        (void)from;
        return {};
    }

    /* The hosts on a path with the fewest links, from the first to the last.
       Empty when there is no path. */
    std::vector<std::string> path(const std::string &from, const std::string &to) const
    {
        (void)from, (void)to;
        return {};
    }
};

int main()
{
    Network n;
    n.add_link("A", "B");
    n.add_link("B", "C");
    n.add_link("C", "A");
    n.add_link("C", "D");
    n.add_host("E");
    for (const std::string &host : n.path("A", "D"))
        std::cout << host << " ";
    std::cout << "\n";
}
