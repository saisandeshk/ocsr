#include <iostream>

/* Prints a line for each ARP message in the capture. Returns the status that the program ends with. */
static int show(const char *path)
{
    std::cerr << path << ": not read yet\n";
    return 2;
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        std::cerr << "usage: ethernet CAPTURE\n";
        return 2;
    }
    return show(argv[1]);
}
