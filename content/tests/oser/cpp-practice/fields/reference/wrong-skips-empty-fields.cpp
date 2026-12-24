#include <iostream>
#include <string>
#include <string_view>
#include <vector>

std::vector<std::string_view> split(std::string_view record)
{
    std::vector<std::string_view> fields;
    for (;;) {
        auto comma = record.find(',');
        if (comma != 0 && !record.empty())
            fields.push_back(record.substr(0, comma));
        if (comma == record.npos)
            return fields;
        record.remove_prefix(comma + 1);
    }
}

int main()
{
    std::string record; // it owns the bytes until the last view is printed
    std::getline(std::cin, record);
    bool first = true;
    for (std::string_view field : split(record)) {
        std::cout << (first ? "[" : " [") << field << ']';
        first = false;
    }
    std::cout << '\n';
}
