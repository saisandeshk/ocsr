#include <algorithm>
#include <iostream>
#include <string>
#include <vector>

struct record {
    std::string name;
    int score;
};

bool before(const record &a, const record &b)
{
    if (a.score != b.score)
        return static_cast<int>(static_cast<unsigned>(b.score) - static_cast<unsigned>(a.score)) < 0;
    return a.name < b.name;
}

std::vector<record> top_three(std::vector<record> records)
{
    std::sort(records.begin(), records.end(), before);
    if (records.size() > 3)
        records.resize(3);
    return records;
}

int main()
{
    std::vector<record> records;
    record r;
    while (std::cin >> r.name >> r.score)
        records.push_back(r);
    for (const record &best : top_three(records))
        std::cout << best.name << ' ' << best.score << '\n';
}
