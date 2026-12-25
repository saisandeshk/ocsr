#include <cstdint>
#include <iostream>
#include <optional>
#include <stdexcept>
#include <string>
#include <vector>

struct Route {
    std::int64_t delay;            /* of all links together */
    std::vector<std::string> path; /* from the first host to the last */
    std::string first_hop;         /* the second host of the path */
};

class Network {
public:
    /* A host without links. Nothing changes when it is known already. */
    void add_host(const std::string &name)
    {
        (void)name;
    }

    /* A link in both directions. The hosts are added when they are new.
       Throws std::invalid_argument when the delay is negative. */
    void add_link(const std::string &a, const std::string &b, std::int64_t delay)
    {
        (void)a, (void)b, (void)delay;
    }

    /* A route with the smallest delay, or nothing when there is none. */
    std::optional<Route> cheapest(const std::string &from, const std::string &to) const
    {
        (void)from, (void)to;
        return std::nullopt;
    }
};

int main()
{
    Network n;
    n.add_link("A", "C", 9);
    n.add_link("A", "B", 2);
    n.add_link("B", "C", 3);
    if (std::optional<Route> r = n.cheapest("A", "C"))
        std::cout << r->delay << " through " << r->first_hop << "\n";
}
