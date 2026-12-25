#include <iostream>

/* Prints the timeline, the totals and the routes. `routes` is nullptr when there is no route table.
   Returns the status that the program ends with. */
static int show(const char *capture, const char *routes)
{
    std::cerr << capture << (routes ? " with routes" : "") << ": not read yet\n";
    return 2;
}

int main(int argc, char **argv)
{
    if (argc != 2 && argc != 3) {
        std::cerr << "usage: flowview CAPTURE [ROUTES]\n";
        return 2;
    }
    return show(argv[1], argc == 3 ? argv[2] : nullptr);
}
