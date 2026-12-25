#include <algorithm>
#include <iostream>
#include <queue>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

class Network {
public:
    void add_host(const std::string &name) { neighbors.try_emplace(name); }

    void add_link(const std::string &a, const std::string &b)
    {
        neighbors[a].push_back(b);
        links.push_back({a, b});
        links.push_back({b, a});
        neighbors[b].push_back(a);
    }

    /* Depth first: the host found last is the next to go on from. */
    std::vector<std::string> reachable(const std::string &from) const
    {
        std::vector<std::string> found;
        if (!neighbors.contains(from))
            return found;
        std::unordered_set<std::string> discovered{from};
        std::vector<std::string> open{from};
        while (!open.empty()) {
            std::string host = open.back();
            open.pop_back();
            found.push_back(host);
            for (const auto &[a, b] : links)
                if (a == host && discovered.insert(b).second)
                    open.push_back(b);
        }
        return found;
    }

    /* Breadth first: hosts leave the queue in the order of their distance. */
    std::vector<std::string> path(const std::string &from, const std::string &to) const
    {
        if (!neighbors.contains(from) || !neighbors.contains(to))
            return {};
        // Whoever discovers a host first is on a shortest way to it, so the first entry stays.
        std::unordered_map<std::string, std::string> discovered_by{{from, from}};
        std::queue<std::string> open{{from}};
        while (!open.empty() && !discovered_by.contains(to)) {
            std::string host = open.front();
            open.pop();
            for (const std::string &next : neighbors.at(host))
                if (discovered_by.try_emplace(next, host).second)
                    open.push(next);
        }
        if (!discovered_by.contains(to))
            return {};
        std::vector<std::string> hosts{to};
        while (hosts.back() != from)
            hosts.push_back(discovered_by.at(hosts.back()));
        std::ranges::reverse(hosts);
        return hosts;
    }

private:
    std::vector<std::pair<std::string, std::string>> links;
    std::unordered_map<std::string, std::vector<std::string>> neighbors;
};

static void print(const std::vector<std::string> &hosts)
{
    for (const std::string &host : hosts)
        std::cout << " " << host;
    std::cout << (hosts.empty() ? " nothing\n" : "\n");
}

int main()
{
    Network n;
    n.add_link("A", "B");
    n.add_link("B", "C");
    n.add_link("C", "A");
    n.add_link("C", "D");
    n.add_host("E");
    std::cout << "reachable from A:";
    print(n.reachable("A"));
    std::cout << "A to D:";
    print(n.path("A", "D"));
    std::cout << "A to E:";
    print(n.path("A", "E"));
}
