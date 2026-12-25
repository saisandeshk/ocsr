#include <algorithm>
#include <cctype>
#include <deque>
#include <iostream>
#include <map>
#include <set>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

enum class mode { shared, exclusive };

/* Who holds which key, and how. Nobody is remembered for waiting. */
class lock_table {
    std::map<char, std::map<int, mode>> holders;

public:
    /* The others that `who` would have to wait for. */
    std::set<int> blockers(int who, char key, mode wanted)
    {
        std::set<int> found;
        for (auto [other, held] : holders[key])
            if (other != who && (wanted == mode::exclusive || held == mode::exclusive))
                found.insert(other);
        return found;
    }

    /* Gives `who` the lock, or returns the others that are in the way. */
    std::set<int> acquire(int who, char key, mode wanted)
    {
        std::set<int> others = blockers(who, key, wanted);
        if (others.empty()) {
            mode &held = holders[key].try_emplace(who, wanted).first->second;
            held = std::max(held, wanted);
        }
        return others;
    }

    void release_all(int who)
    {
        for (auto &[key, all] : holders)
            all.erase(who);
    }
};

using counters = std::map<char, long long>;

/* A line such as "1 ADD x -3" or "1 COMMIT". */
struct command {
    int who;
    std::string what;
    char key;
    long long delta;
};

inline std::istream &operator>>(std::istream &in, command &c)
{
    c.delta = 0;
    in >> c.who >> c.what;
    if (c.what == "READ" || c.what == "ADD")
        in >> c.key;
    if (c.what == "ADD")
        in >> c.delta;
    return in;
}

inline std::ostream &operator<<(std::ostream &out, const command &c)
{
    out << c.who << ' ' << c.what;
    if (c.what == "READ" || c.what == "ADD")
        out << ' ' << c.key;
    if (c.what == "ADD")
        out << ' ' << c.delta;
    return out;
}

/* A line such as "x=10 y=4". */
inline counters read_counters(std::istream &in)
{
    counters all;
    std::string line;
    std::getline(in, line);
    std::istringstream words(line);
    for (std::string word; words >> word;)
        all[word[0]] = std::stoll(word.substr(2));
    return all;
}

inline std::ostream &operator<<(std::ostream &out, const counters &all)
{
    const char *between = "";
    for (auto [key, value] : all) {
        out << between << key << '=' << value;
        between = " ";
    }
    return out;
}

enum class outcome { goes_on, waits, ended };

/* The counters, and what is needed to undo and to isolate the transactions that change them. */
class database {
    lock_table locks;
    std::map<int, counters> before; /* for each transaction, what it found where it made changes */

    void end(int who)
    {
        before.erase(who);
        locks.release_all(who);
    }

    static mode needs(const command &c)
    {
        return c.what == "READ" ? mode::shared : mode::exclusive;
    }

public:
    counters now;

    explicit database(counters start) : now(std::move(start))
    {
    }

    /* The others that a READ or ADD would have to wait for. */
    std::set<int> blockers(const command &c)
    {
        return locks.blockers(c.who, c.key, needs(c));
    }

    /* The old values are back before anyone else can look. */
    void abort(int who)
    {
        for (auto [key, value] : before[who])
            now[key] = value;
        end(who);
        std::cout << who << " ABORT\n";
    }

    /* Runs a command, if nobody is in the way, and prints the line of the trace. */
    outcome run(const command &c)
    {
        if (c.what == "ABORT") {
            abort(c.who);
            return outcome::ended;
        }
        if (c.what == "COMMIT") {
            end(c.who);
            std::cout << c << '\n';
            return outcome::ended;
        }
        std::set<int> others = locks.acquire(c.who, c.key, needs(c));
        if (!others.empty()) {
            std::cout << c.who << " waits for";
            for (int other : others)
                std::cout << ' ' << other;
            std::cout << '\n';
            return outcome::waits;
        }
        long long &counter = now.at(c.key);
        if (c.what == "ADD") {
            long long sum;
            if (__builtin_add_overflow(counter, c.delta, &sum)) {
                abort(c.who);
                return outcome::ended;
            }
            before[c.who].try_emplace(c.key, counter); /* only the first change finds the original */
            counter = sum;
        }
        std::cout << c << " = " << counter << '\n';
        return outcome::goes_on;
    }
};

/* Transactions that run one command at a turn. One that is blocked stays at that command. */
class scheduler {
    struct transaction {
        std::deque<command> left;
        bool waits = false;
    };

    std::map<int, transaction> active;

    /* Follows the waits from `who`. `way` leads here; when true is returned, it is the cycle. */
    bool finds_cycle(int who, std::vector<int> &way, std::set<int> &seen)
    {
        if (auto at = std::ranges::find(way, who); at != way.end()) {
            way.erase(way.begin(), at); /* what only led to the cycle */
            return true;
        }
        auto at = active.find(who);
        if (!seen.insert(who).second || at == active.end() || !at->second.waits)
            return false;
        way.push_back(who);
        for (int other : db.blockers(at->second.left.front())) /* those of now, not of the last attempt */
            if (finds_cycle(other, way, seen))
                return true;
        way.pop_back();
        return false;
    }

    std::vector<int> cycle()
    {
        std::vector<int> way;
        std::set<int> seen;
        for (auto &[who, one] : active)
            if (finds_cycle(who, way, seen))
                break;
        return way;
    }

public:
    database db;

    explicit scheduler(counters start) : db(std::move(start))
    {
    }

    void add(const command &c)
    {
        active[c.who].left.push_back(c);
    }

    void turn(int who)
    {
        auto at = active.find(who);
        if (at == active.end())
            return;
        transaction &one = at->second;
        outcome how = db.run(one.left.front());
        one.waits = how == outcome::waits;
        if (how == outcome::goes_on)
            one.left.pop_front();
        if (how == outcome::ended)
            active.erase(at);
        for (auto found = cycle(); !found.empty(); found = cycle()) {
            int victim = std::ranges::max(found);
            db.abort(victim);
            active.erase(victim);
        }
    }

    /* Who has a turn after `who`: the next ID that is active, or the first again. 0 when all have ended. */
    int next(int who) const
    {
        auto at = active.upper_bound(who);
        if (at == active.end())
            at = active.begin();
        return at == active.end() ? 0 : at->first;
    }

    void report() const
    {
        for (auto &[who, one] : active)
            std::cout << "left " << one.left.front() << '\n';
    }
};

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
        for (auto earlier = history.begin(); earlier != later; ++earlier)
            if (earlier->who != later->who && earlier->key == later->key &&
                (earlier->what == 'W' || later->what == 'W'))
                found.insert({ earlier->who, later->who, later->key });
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

static int run(std::istream &in)
{
    scheduler all(read_counters(in));
    std::cout << all.db.now << '\n';
    for (command c; in >> c;)
        all.add(c);
    in.clear(); /* "turns" was no number */
    if (std::string turns; in >> turns)
        for (int who; in >> who;)
            all.turn(who);
    else
        for (int who = all.next(0); who; who = all.next(who))
            all.turn(who);
    all.report();
    std::cout << all.db.now << '\n';
    return 0;
}

/* An accepted READ or ADD, with the value of the trace. */
struct event {
    command what;
    long long value;
};

static int verify(std::istream &in)
{
    counters now = read_counters(in), end;
    std::vector<event> events;
    std::set<int> committed;
    for (std::string line; std::getline(in, line);) {
        std::istringstream words(line);
        if (!std::isdigit(line[0])) { /* the last one of these is the line of the counters */
            if (!line.starts_with("left"))
                end = read_counters(words);
            continue;
        }
        event e;
        std::string equals;
        words >> e.what;
        if (e.what.what == "COMMIT")
            committed.insert(e.what.who);
        else if (words >> equals >> e.value && equals == "=")
            events.push_back(e);
    }
    std::erase_if(events, [&](const event &e) { return !committed.contains(e.what.who); });

    std::vector<operation> history;
    for (const event &e : events) {
        history.push_back({ 'R', e.what.who, e.what.key });
        if (e.what.what == "ADD")
            history.push_back({ 'W', e.what.who, e.what.key });
    }
    const std::set<edge> edges = conflicts(history);
    const search found(history, edges);
    if (!found.cycle.empty()) {
        std::cout << "cycle\n";
        return 1;
    }

    bool same = true;
    for (int who : found.order)
        for (const event &e : events)
            if (e.what.who == who) {
                long long &counter = now.at(e.what.key);
                same &= !__builtin_add_overflow(counter, e.what.delta, &counter) && counter == e.value;
            }
    long long before = 0, after = 0;
    for (auto [key, value] : now)
        before += value;
    for (auto [key, value] : end)
        after += value;
    if (!same || before != after) {
        std::cout << "differs\n";
        return 1;
    }
    std::cout << "order";
    for (int who : found.order)
        std::cout << ' ' << who;
    std::cout << '\n';
    return 0;
}

int main(int argc, char **argv)
{
    bool verifies = argc > 1 && std::string(argv[1]) == "verify";
    return verifies ? verify(std::cin) : run(std::cin);
}
