#include <cstddef>
#include <fstream>
#include <iostream>
#include <string>
#include <string_view>
#include <vector>

/* The fewest insertions, deletions and substitutions of one byte that turn one word into the other. */
std::size_t edit_distance(std::string_view a, std::string_view b)
{
    (void)a, (void)b;
    return 0;
}

int main(int argc, char **argv)
{
    // Print the words of the file argv[3] that are at most argv[2] away from argv[1].
    (void)argc, (void)argv;
}
