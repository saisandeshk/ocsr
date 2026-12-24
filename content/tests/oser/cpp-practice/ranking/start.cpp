#include <algorithm>
#include <iostream>
#include <string>
#include <vector>

struct record {
    std::string name;
    int score;
};

/* Whether a stands before b: the higher score, then the smaller name. */
bool before(const record &a, const record &b)
{
    (void)a, (void)b;
    return false;
}

/* The best three in order, or all of them when there are fewer. */
std::vector<record> top_three(std::vector<record> records)
{
    return records;
}

int main()
{
    // Read a name and a score per line and print the best three.
}
