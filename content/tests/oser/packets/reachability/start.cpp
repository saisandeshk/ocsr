#include <iostream>
#include <sstream>
#include <string>

int main(int argc, char **argv)
{
    if (argc != 3) {
        std::cerr << "usage: hops FROM TO < NETWORK\n";
        return 2;
    }
    const std::string from = argv[1], to = argv[2];
    for (std::string line; std::getline(std::cin, line);) {
        std::istringstream words(line);
        std::string host, neighbor;
        words >> host >> neighbor; /* neighbor stays empty when the line has one name */
    }
    std::cout << "reachable " << from << '\n';
    std::cout << "inspected 0\n";
    std::cout << "no path\n";
}
