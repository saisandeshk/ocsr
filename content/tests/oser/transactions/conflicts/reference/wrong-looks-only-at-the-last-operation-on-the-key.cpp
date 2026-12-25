#include <algorithm>
#include <iostream>
#include <map>
#include <set>
#include <string>
#include <vector>

struct operation {
    char what; /* 'R' or 'W' */
    int who;
    char key;
};

struct edge {
    int from, to;
    char key;
    auto operator<=>(const edge &) const = default;
};

static std::set<edge> conflicts(const std::vector<operation> &history)
{
    std::set<edge> found;
    for (auto later = history.begin(); later != history.end(); ++later)
        for (auto earlier = later; earlier != history.begin();) {
            --earlier;
            if (earlier->key != later->key)
                continue;
            if (earlier->who != later->who && (earlier->what == 'W' || later->what == 'W'))
                found.insert({ earlier->who, later->who, later->key });
            break;
        }
    return found;
}

/* A depth-first search. It ends with an order of all transactions, or with the first cycle it meets. */
class search {
    enum state { unseen, on_the_way, done };
    const std::set<edge> &edges;
    std::map<int, state> states;
    std::vector<edge> way; /* the edges from where the search began to where it is */

    bool finds_cycle(int who)
    {
        states[who] = on_the_way;
        for (const edge &e : edges) {
            if (e.from != who || states[e.to] == done)
                continue;
            way.push_back(e);
            if (states[e.to] == on_the_way) {
                cycle.assign(std::ranges::find(way, e.to, &edge::from), way.end());
                return true;
            }
            if (finds_cycle(e.to))
                return true;
            way.pop_back();
        }
        states[who] = done;
        order.insert(order.begin(), who); /* all that must come after it are there already */
        return false;
    }

public:
    std::vector<int> order;
    std::vector<edge> cycle;

    search(const std::vector<operation> &history, const std::set<edge> &edges) : edges(edges)
    {
        for (const operation &op : history)
            if (states[op.who] == unseen && finds_cycle(op.who))
                return;
    }
};

static std::vector<operation> read_history(std::istream &in)
{
    std::vector<operation> history;
    for (std::string word; in >> word;)
        history.push_back({ word[0], word[1] - '0', word[3] });
    return history;
}

int main(int argc, char **argv)
{
    bool explain = argc > 1 && std::string(argv[1]) == "explain";
    std::vector<operation> history = read_history(std::cin);
    std::set<edge> edges = conflicts(history);
    search found(history, edges);
    if (!explain) {
        std::cout << (found.cycle.empty() ? "acyclic\n" : "cycle\n");
        return 0;
    }
    for (const edge &e : edges)
        std::cout << e.from << ' ' << e.to << ' ' << e.key << '\n';
    if (found.cycle.empty()) {
        std::cout << "order";
        for (int who : found.order)
            std::cout << ' ' << who;
    } else {
        std::cout << "cycle " << found.cycle.front().from;
        for (const edge &e : found.cycle)
            std::cout << ' ' << e.key << ' ' << e.to;
    }
    std::cout << '\n';
}
