#include <iostream>
#include <map>
#include <string>

int main(int argc, char **argv)
{
    if (argc != 2) {
        std::cerr << "usage: compaction SNAPSHOT < HISTORY\n";
        return 2;
    }
    std::map<std::string, std::string> values;
    for (std::string line; std::getline(std::cin, line);)
        std::cout << line << '\n';
    std::cerr << argv[1] << ": nothing is written yet\n";
    return 1;
}
