#include <iostream>
#include <sstream>
#include <string>

int main()
{
    for (std::string line; std::getline(std::cin, line);) {
        std::istringstream words(line);
        char direction;
        unsigned number, length;
        words >> direction >> number >> length;
        bool syn = false, fin = false;
        for (std::string flag; words >> flag;) {
            syn = syn || flag == "SYN";
            fin = fin || flag == "FIN";
        }
        std::cout << direction << " nothing\n";
    }
}
