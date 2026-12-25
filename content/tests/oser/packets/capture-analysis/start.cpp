#include <cstdint>
#include <fstream>
#include <iostream>
#include <iterator>
#include <span>
#include <vector>

using Bytes = std::span<const std::uint8_t>;

/* What a frame carries, layer by layer. Each decoder gets only the bytes that belong to it. */
static void describe(Bytes frame)
{
    (void)frame;
    std::cout << "other\n";
}

int main(int argc, char **argv)
{
    if (argc < 2 || argc > 3) {
        std::cerr << "usage: capture-analysis capture [routes]\n";
        return 2;
    }
    std::ifstream in(argv[1], std::ios::binary);
    std::vector<std::uint8_t> file{std::istreambuf_iterator<char>(in), {}};

    /* One line for each record, then two for each connection, then the routes. */
    describe(file);
    return 0;
}
