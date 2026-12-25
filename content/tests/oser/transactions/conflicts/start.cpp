#include <iostream>
#include <string>
#include <vector>

struct operation {
    char what; /* 'R' or 'W' */
    int who;
    char key;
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
    if (explain)
        std::cout << "order\n";
    else
        std::cout << history.size() << " operations\n";
}
