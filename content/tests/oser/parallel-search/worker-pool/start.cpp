#include <condition_variable>
#include <iostream>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

int main(int argc, char **argv)
{
    int first = 1, workers = 4;
    if (argc > 2 && std::string(argv[1]) == "-j") {
        workers = std::stoi(argv[2]);
        first = 3;
    }
    if (first >= argc) {
        std::cerr << "usage: pfind [-j workers] text file...\n";
        return 2;
    }
    (void)workers;
    // Hand the files to the workers. Print what they find, one line for each match, and then the total.
}
