#include <iostream>
#include <string>

struct Options {
    int clients;         // the port for clients
    int peer;            // the port on which the primary waits for the follower
    std::string journal; // the file
};

// Answers updates and reads, and sends the follower what it does not have.
static int primary(const Options &o)
{
    (void)o;
    return 1;
}

// Keeps the second copy, and answers reads from it.
static int follower(const Options &o)
{
    (void)o;
    return 1;
}

int main(int argc, char **argv)
{
    std::string role = argc == 5 ? argv[1] : "";
    if (role != "primary" && role != "follower") {
        std::cerr << "usage: primary-backup primary|follower CLIENTS PEER JOURNAL\n";
        return 2;
    }
    Options o{std::stoi(argv[2]), std::stoi(argv[3]), argv[4]};
    return role == "primary" ? primary(o) : follower(o);
}
