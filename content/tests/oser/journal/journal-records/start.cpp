#include <iostream>
#include <string>
#include <vector>

/* Adds a record for each value to the end of the journal. */
static int append(const std::string &path, const std::vector<std::string> &values)
{
    std::cerr << path << ": " << values.size() << " values are not written yet\n";
    return 1;
}

/* Prints where each record begins, its number and its value. */
static int list(const std::string &path)
{
    std::cerr << path << ": not read yet\n";
    return 1;
}

int main(int argc, char **argv)
{
    std::vector<std::string> args(argv + 1, argv + argc);
    if (args.size() >= 2 && args[0] == "append")
        return append(args[1], { args.begin() + 2, args.end() });
    if (args.size() == 2 && args[0] == "list")
        return list(args[1]);
    std::cerr << "usage: journal-records append FILE VALUE... | list FILE\n";
    return 2;
}
