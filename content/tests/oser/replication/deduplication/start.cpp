#include <iostream>
#include <string>

int main(int argc, char **argv)
{
    if (argc != 3) {
        std::cerr << "usage: deduplication FILE START\n";
        return 2;
    }
    std::string path = argv[1]; // the state, which may not be there yet
    std::string client;
    long number, amount;
    while (std::cin >> client >> number >> amount) {
        // Has this client asked this before? Answer, and remember the answer.
        std::cout << "refused" << std::endl;
    }
}
