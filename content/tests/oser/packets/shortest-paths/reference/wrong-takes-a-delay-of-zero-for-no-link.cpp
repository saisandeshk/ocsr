#include <algorithm>
#include <charconv>
#include <cstddef>
#include <cstdint>
#include <functional>
#include <iostream>
#include <map>
#include <optional>
#include <queue>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

using delay = std::uint64_t;
constexpr delay too_long = delay{ 1 } << 63; /* stands for all sums from here on. One more delay added to it still fits. */

static delay parse(const std::string &text)
{
    delay d;
    const auto [end, error] = std::from_chars(text.data(), text.data() + text.size(), d);
    if (error != std::errc() || end != text.data() + text.size() || d >= too_long)
        throw std::runtime_error("\"" + text + "\" is not a delay");
    return d;
}

/* Hosts are numbers from 0 on. Each link stands in the lists of both its hosts. */
class network {
    std::map<std::string, std::size_t> numbers;

    std::size_t add(const std::string &name)
    {
        auto [at, fresh] = numbers.try_emplace(name, names.size());
        if (fresh) {
            names.push_back(name);
            links.emplace_back();
        }
        return at->second;
    }

public:
    struct link {
        std::size_t to;
        delay takes;
    };
    std::vector<std::string> names;
    std::vector<std::vector<link>> links;

    explicit network(std::istream &in)
    {
        for (std::string line; std::getline(in, line);) {
            std::istringstream words(line);
            std::string one, other, takes;
            if (!(words >> one))
                continue;
            const std::size_t a = add(one);
            if (words >> other >> takes) {
                const std::size_t b = add(other);
                if (parse(takes)) {
                    links[a].push_back({ b, parse(takes) });
                    links[b].push_back({ a, parse(takes) });
                }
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

using path = std::vector<std::size_t>;

struct route {
    path way; /* empty when there is none */
    delay takes = 0;
};

/* Dijkstra's algorithm. With `each` all links take the same, and the way is one with the fewest links. */
static route best(const network &net, std::size_t from, std::size_t to, std::optional<delay> each = {})
{
    struct entry {
        delay takes;
        std::size_t before;
    };
    std::vector<std::optional<entry>> found(net.names.size());
    std::vector<bool> settled(net.names.size());
    using place = std::pair<delay, std::size_t>;
    std::priority_queue<place, std::vector<place>, std::greater<>> waiting; /* the smallest delay first */

    found[from] = { 0, from };
    waiting.push({ 0, from });
    while (!waiting.empty() && !settled[to]) {
        const std::size_t host = waiting.top().second;
        waiting.pop();
        if (settled[host]) /* an older entry: a shorter path was found after it */
            continue;
        settled[host] = true;
        for (const network::link &l : net.links[host]) {
            const delay takes = std::min(found[host]->takes + each.value_or(l.takes), too_long);
            if (!found[l.to] || takes < found[l.to]->takes) {
                found[l.to] = { takes, host };
                waiting.push({ takes, l.to });
            }
        }
    }
    if (!found[to])
        return {};
    if (found[to]->takes == too_long)
        throw std::runtime_error("the least delay is too large");
    route r{ { to }, found[to]->takes };
    while (r.way.back() != from)
        r.way.push_back(found[r.way.back()]->before);
    std::ranges::reverse(r.way);
    return r;
}

static void print(const char *what, const network &net, const path &way)
{
    std::cout << what;
    for (std::size_t host : way)
        std::cout << ' ' << net.names[host];
    std::cout << '\n';
}

int main(int argc, char **argv)
{
    if (argc != 3) {
        std::cerr << "usage: delays FROM TO < NETWORK\n";
        return 2;
    }
    try {
        const network net(std::cin);
        const std::size_t from = net.at(argv[1]), to = net.at(argv[2]);
        const route fastest = best(net, from, to);
        if (fastest.way.empty()) {
            std::cout << "no path\n";
            return 0;
        }
        print("hops", net, best(net, from, to, 1).way);
        print("path", net, fastest.way);
        std::cout << "delay " << fastest.takes << "\nnext " << net.names[fastest.way.at(1)] << '\n';
        return 0;
    } catch (const std::exception &e) {
        std::cerr << "delays: " << e.what() << '\n';
        return 2;
    }
}
