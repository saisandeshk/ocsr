#include <cstdint>
#include <iostream>
#include <string>

/* One line of the input. */
struct Segment {
    char direction; /* > or < */
    std::uint32_t sequence;
    std::string flags; /* S and F take a position */
    std::uint32_t length;
};

int main()
{
    Segment s;
    while (std::cin >> s.direction >> s.sequence >> s.flags >> s.length) {
        /* Which of its positions are new, and which were there before? */
        std::cout << s.direction << " nothing\n";
    }
    /* How many bytes did each direction have, and what is missing? */
}
