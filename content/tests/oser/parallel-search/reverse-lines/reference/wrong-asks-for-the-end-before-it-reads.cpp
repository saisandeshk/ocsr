#include <iostream>
#include <string>
#include <vector>

int main()
{
    std::vector<std::string> lines;
    while (!std::cin.eof()) {
        std::string line;
        std::getline(std::cin, line);
        lines.push_back(line);
    }
    for (std::size_t n = lines.size(); n > 0; n--)
        std::cout << n << ' ' << lines[n - 1] << '\n';
}
