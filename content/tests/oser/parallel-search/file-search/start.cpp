#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <string_view>

/* A text file that is read line by line. */
class line_file {
public:
    explicit line_file(const std::string &path)
    {
        (void)path;
    }

    /* The next line without its line break. False when there is none left. */
    bool next(std::string &line)
    {
        (void)line;
        return false;
    }
};

/* Whether the text occurs in the line. */
bool contains(std::string_view line, std::string_view text)
{
    (void)line, (void)text;
    return false;
}

int main(int argc, char **argv)
{
    // Print the number of each line of the file argv[2] that contains argv[1].
    (void)argc, (void)argv;
}
