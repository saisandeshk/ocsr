#include <algorithm>
#include <cstdint>
#include <functional>
#include <iostream>
#include <limits>
#include <optional>
#include <queue>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

struct Route {
    std::int64_t delay;            /* of all links together */
    std::vector<std::string> path; /* from the first host to the last */
    std::string first_hop;         /* the second host of the path */
};

class Network {
public:
    void add_host(const std::string &name) { links.try_emplace(name); }

    void add_link(const std::string &a, const std::string &b, std::int64_t delay)
    {
        if (delay < 0)
            throw std::invalid_argument("a delay cannot be negative");
        put(links[a], {b, delay});
        put(links[b], {a, delay});
    }

    std::optional<Route> cheapest(const std::string &from, const std::string &to) const
    {
        if (!links.contains(from) || !links.contains(to))
            return std::nullopt;

        std::unordered_map<std::string, Best> best{{from, {0, from}}};
        using Entry = std::pair<std::int64_t, std::string>;
        std::priority_queue<Entry, std::vector<Entry>, std::greater<>> open{{}, {{0, from}}};
        while (!open.empty()) {
            auto [delay, host] = open.top();
            open.pop();
            if (delay > best.at(host).delay)
                continue; // a better way was found after this entry was made
            if (host == to)
                break; // no way through the others can become smaller than this one
            for (const Link &link : links.at(host)) {
                if (link.delay > std::numeric_limits<std::int64_t>::max() - delay)
                    continue; // too long to be counted
                const std::int64_t all = delay + link.delay;
                auto [known, is_new] = best.try_emplace(link.to, Best{all, host});
                if (!is_new && known->second.delay <= all)
                    continue;
                known->second = {all, host};
                open.push({all, link.to});
            }
        }
        if (!best.contains(to))
            return std::nullopt;

        Route route{best.at(to).delay, {to}, ""};
        while (route.path.back() != from)
            route.path.push_back(best.at(route.path.back()).before);
        std::ranges::reverse(route.path);
        if (route.path.size() > 1)
            route.first_hop = route.path[1];
        return route;
    }

private:
    struct Link {
        std::string to;
        std::int64_t delay;
    };
    struct Best {
        std::int64_t delay;
        std::string before; /* the host before this one on the way */
    };
    std::unordered_map<std::string, std::vector<Link>> links;

    static void put(std::vector<Link> &all, const Link &link)
    {
        std::erase_if(all, [&](const Link &l) { return l.to == link.to; });
        all.push_back(link);
    }
};

int main()
{
    Network n;
    n.add_link("A", "C", 9);
    n.add_link("A", "B", 2);
    n.add_link("B", "C", 3);
    n.add_host("D");
    for (const char *to : {"C", "D"}) {
        std::cout << "A to " << to << ":";
        if (std::optional<Route> r = n.cheapest("A", to)) {
            for (const std::string &host : r->path)
                std::cout << " " << host;
            std::cout << ", delay " << r->delay << ", first to " << r->first_hop << "\n";
        } else {
            std::cout << " no route\n";
        }
    }
}
