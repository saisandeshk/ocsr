#include <iostream>
#include <map>
#include <set>
#include <sstream>
#include <string>
#include <vector>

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

static int run(std::istream &in)
{
    counters now = read_counters(in);
    std::cout << now << '\n';
    for (command c; in >> c;)
        ;
    std::cout << now << '\n';
    return 0;
}

static int verify(std::istream &in)
{
    counters start = read_counters(in);
    for (std::string line; std::getline(in, line);)
        ;
    std::cout << "order\n";
    return 0;
}

int main(int argc, char **argv)
{
    bool verifies = argc > 1 && std::string(argv[1]) == "verify";
    return verifies ? verify(std::cin) : run(std::cin);
}
