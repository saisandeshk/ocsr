#include <iostream>
#include <string>
#include <vector>

int main()
{
    std::vector<std::string> lines;
    for (std::string line; std::getline(std::cin, line);)
        lines.push_back(std::move(line));
    for (std::size_t n = lines.size(); n > 0; n--)
        std::cout << lines.size() - n + 1 << ' ' << lines[n - 1] << '\n';
}
