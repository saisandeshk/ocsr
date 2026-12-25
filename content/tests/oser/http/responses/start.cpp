#include <cstdio>
#include <fcntl.h>
#include <iostream>
#include <string>
#include <string_view>
#include <sys/stat.h>
#include <unistd.h>

struct Page {
    std::string_view route, file, type;
};

constexpr Page pages[] = {
    {"/", "site/index.html", "text/html"},
    {"/style.css", "site/style.css", "text/css"},
    {"/logo.png", "site/logo.png", "image/png"},
};

int main(int argc, char **argv)
{
    if (argc != 3) {
        std::cerr << "usage: responses METHOD ROUTE\n";
        return 2;
    }
    std::string_view method = argv[1], route = argv[2];
    // Find the route, and write the response to the standard output.
    (void)method, (void)route, (void)pages;
}
