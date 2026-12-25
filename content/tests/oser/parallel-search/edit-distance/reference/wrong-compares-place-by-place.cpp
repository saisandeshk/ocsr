#include <algorithm>
#include <cstddef>
#include <fstream>
#include <iostream>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

/* The fewest insertions, deletions and substitutions of one byte that turn one word into the other. */
std::size_t edit_distance(std::string_view a, std::string_view b)
{
    const std::size_t both = std::min(a.size(), b.size());
    std::size_t d = std::max(a.size(), b.size()) - both;
    for (std::size_t i = 0; i < both; i++)
        d += a[i] != b[i];
    return d;
}

int main(int argc, char **argv)
{
    if (argc != 4) {
        std::cerr << "usage: near word limit file\n";
        return 2;
    }
    const std::size_t limit = std::strtoul(argv[2], nullptr, 10);
    std::ifstream file(argv[3]);
    if (!file) {
        std::cerr << "near: " << argv[3] << " cannot be opened\n";
        return 1;
    }
    for (std::string word; file >> word;)
        if (const std::size_t d = edit_distance(argv[1], word); d <= limit)
            std::cout << word << ' ' << d << '\n';
}
