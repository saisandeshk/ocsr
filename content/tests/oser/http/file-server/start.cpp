#include <iostream>

int main(int argc, char **argv)
{
    if (argc != 3) {
        std::cerr << "usage: tinyhttp PORT MILLISECONDS\n";
        return 2;
    }
    // Listen on 127.0.0.1 at the port argv[1].
    // One loop watches all sockets, and workers open the files.
}
