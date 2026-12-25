#include <iostream>
#include <sstream>
#include <string>

int main(int argc, char **argv)
{
    if (argc != 3) {
        std::cerr << "usage: delays FROM TO < NETWORK\n";
        return 2;
    }
    for (std::string line; std::getline(std::cin, line);) {
        std::istringstream words(line);
        std::string host, neighbor, delay;
        words >> host >> neighbor >> delay; /* the last two stay empty when the line has one name */
    }
    std::cout << "no path\n";
}
