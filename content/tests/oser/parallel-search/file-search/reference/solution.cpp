#include <cerrno>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <system_error>

/* A text file that is read line by line. The stream closes it. */
class line_file {
public:
    explicit line_file(const std::string &path) : name(path), stream(path, std::ios::binary)
    {
        if (!stream)
            throw std::system_error(errno, std::generic_category(), path);
    }

    /* The next line without its line break. False when there is none left. */
    bool next(std::string &line)
    {
        if (std::getline(stream, line))
            return true;
        // The end of the file is no error, but it is not the only reason to come here.
        if (stream.bad())
            throw std::runtime_error(name + ": cannot be read");
        return false;
    }

private:
    std::string name;
    std::ifstream stream;
};

/* Whether the text occurs in the line. */
bool contains(std::string_view line, std::string_view text)
{
    return line.find(text) != std::string_view::npos;
}

int main(int argc, char **argv)
{
    if (argc != 3) {
        std::cerr << "usage: findone text file\n";
        return 2;
    }
    try {
        line_file file(argv[2]);
        std::string line;
        for (long number = 1; file.next(line); number++)
            if (contains(line, argv[1]))
                std::cout << number << '\n';
    } catch (const std::exception &e) {
        std::cerr << "findone: " << e.what() << '\n';
        return 1;
    }
}
