#include <iostream>
#include <map>
#include <set>
#include <sstream>
#include <string>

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

/* The counters, and what is needed to undo and to isolate the transactions that change them. */
class database {
public:
    counters now;

    /* Runs a command, if nobody is in the way, and prints the line of the trace. */
    void run(const command &c)
    {
        std::cout << c << '\n';
    }
};

int main()
{
    database db{ read_counters(std::cin) };
    std::cout << db.now << '\n';
    for (command c; std::cin >> c;)
        db.run(c);
    std::cout << db.now << '\n';
}
