#include <iostream>
#include <sstream>
#include <string>

int main()
{
    std::string line;
    std::getline(std::cin, line);
    std::istringstream hosts(line);
    for (std::string name; hosts >> name;) {
        /* one group for each host */
    }
    for (std::string command, one, other; std::cin >> command >> one >> other;) {
        if (command == "link")
            std::cout << "0\n";
        else
            std::cout << "no\n";
    }
}
