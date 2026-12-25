#include <algorithm>
#include <iostream>
#include <map>
#include <set>
#include <sstream>
#include <string>
#include <utility>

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
        if (c.what == "READ" && !before[c.who].contains(c.key))
            locks.release_all(c.who);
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

int main()
{
    database db(read_counters(std::cin));
    std::cout << db.now << '\n';
    std::set<int> ended;
    for (command c; std::cin >> c;)
        if (!ended.contains(c.who) && db.run(c) == outcome::ended)
            ended.insert(c.who);
    std::cout << db.now << '\n';
}
