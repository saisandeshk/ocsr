#include <algorithm>
#include <cstddef>
#include <iostream>
#include <map>
#include <optional>
#include <queue>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

/* Hosts are numbers from 0 on. Each link stands in the lists of both its hosts. */
class network {
    std::map<std::string, std::size_t> numbers;

    std::size_t add(const std::string &name)
    {
        auto [at, fresh] = numbers.try_emplace(name, names.size());
        if (fresh) {
            names.push_back(name);
            neighbors.emplace_back();
        }
        return at->second;
    }

public:
    std::vector<std::string> names;
    std::vector<std::vector<std::size_t>> neighbors;

    explicit network(std::istream &in)
    {
        for (std::string line; std::getline(in, line);) {
            std::istringstream words(line);
            std::string one, other;
            if (!(words >> one))
                continue;
            const std::size_t a = add(one);
            if (words >> other) {
                const std::size_t b = add(other);
                neighbors[a].push_back(b);
                neighbors[b].push_back(a);
            }
        }
    }

    std::size_t at(const std::string &name) const
    {
        auto found = numbers.find(name);
        if (found == numbers.end())
            throw std::runtime_error(name + " is not in the network");
        return found->second;
    }
};

struct reached {
    std::vector<std::size_t> hosts;
    std::size_t inspected = 0;
};

/* Depth first. The stack holds hosts that were discovered and not visited yet. */
static reached everyone(const network &net, std::size_t from)
{
    reached all;
    std::vector<bool> discovered(net.names.size());
    std::vector<std::size_t> stack{ from };
    discovered[from] = true;
    while (!stack.empty()) {
        const std::size_t host = stack.back();
        stack.pop_back();
        all.hosts.push_back(host);
        for (std::size_t next : net.neighbors[host]) {
            all.inspected++;
            if (!discovered[next]) {
                discovered[next] = true;
                stack.push_back(next);
            }
        }
    }
    return all;
}

/* Breadth first, so that each host is discovered on a shortest path. Empty when there is none. */
static std::vector<std::size_t> shortest(const network &net, std::size_t from, std::size_t to)
{
    std::vector<std::optional<std::size_t>> before(net.names.size());
    std::queue<std::size_t> waiting({ from });
    before[from] = from;
    std::vector<bool> visited(net.names.size());
    while (!waiting.empty()) {
        const std::size_t host = waiting.front();
        waiting.pop();
        visited[host] = true;
        for (std::size_t next : net.neighbors[host])
            if (!visited[next]) {
                if (!before[next])
                    waiting.push(next);
                before[next] = host;
            }
    }
    if (!before[to])
        return {};
    std::vector<std::size_t> path{ to };
    while (path.back() != from)
        path.push_back(*before[path.back()]);
    std::ranges::reverse(path);
    return path;
}

int main(int argc, char **argv)
{
    if (argc != 3) {
        std::cerr << "usage: hops FROM TO < NETWORK\n";
        return 2;
    }
    try {
        const network net(std::cin);
        const std::size_t from = net.at(argv[1]), to = net.at(argv[2]);
        const reached all = everyone(net, from);
        std::cout << "reachable";
        for (std::size_t host : all.hosts)
            std::cout << ' ' << net.names[host];
        std::cout << "\ninspected " << all.inspected << '\n';

        const std::vector<std::size_t> path = shortest(net, from, to);
        std::cout << (path.empty() ? "no path" : "path");
        for (std::size_t host : path)
            std::cout << ' ' << net.names[host];
        std::cout << '\n';
        return 0;
    } catch (const std::exception &e) {
        std::cerr << "hops: " << e.what() << '\n';
        return 2;
    }
}
