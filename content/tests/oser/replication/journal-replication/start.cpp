#include <iostream>
#include <string>

// Stores what comes from the input, and sends the follower what it does not have.
static int primary(int port, const std::string &journal)
{
    (void)port, (void)journal;
    return 1;
}

// Stores what the primary sends, and says how far it has come.
static int follower(int port, const std::string &journal)
{
    (void)port, (void)journal;
    return 1;
}

int main(int argc, char **argv)
{
    std::string role = argc == 4 ? argv[1] : "";
    if (role == "primary")
        return primary(std::stoi(argv[2]), argv[3]);
    if (role == "follower")
        return follower(std::stoi(argv[2]), argv[3]);
    std::cerr << "usage: journal-replication primary|follower PORT JOURNAL\n";
    return 2;
}
