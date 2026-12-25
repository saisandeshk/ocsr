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
    // A cell is the distance between the first i bytes of a and the first j bytes of b. It needs only the row above it
    // and its own.
    std::vector<std::size_t> above(b.size() + 1), row(b.size() + 1);
    for (std::size_t j = 0; j <= b.size(); j++)
        row[j] = j; // from nothing: insert them all
    for (std::size_t i = 1; i <= a.size(); i++) {
        std::swap(above, row);
        row[0] = i; // to nothing: delete them all
        for (std::size_t j = 1; j <= b.size(); j++) {
            const std::size_t replaced = above[j - 1] + (a[i - 1] != b[j - 1] ? 2 : 0);
            row[j] = std::min({ replaced, above[j] + 1, row[j - 1] + 1 });
        }
    }
    return row[b.size()];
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
