#include <cstdio>
#include <fcntl.h>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <unistd.h>

// What a client asked last, and what it was told.
struct Last {
    long number, amount, answer;
};

struct State {
    long value;
    std::map<std::string, Last> clients;
};

static bool load(const std::string &path, State &state)
{
    std::ifstream in(path);
    if (!in)
        return false;
    in >> state.value;
    std::string client;
    Last last;
    while (in >> client >> last.number >> last.amount >> last.answer)
        state.clients[client] = last;
    return true;
}

// The value and the answers change together or not at all: a whole new file takes the place of the old one.
static bool save(const std::string &path, const State &state)
{
    std::ostringstream text;
    text << state.value << '\n';
    for (const auto &[client, last] : state.clients)
        text << client << ' ' << last.number << ' ' << last.amount << ' ' << last.answer << '\n';
    std::string bytes = text.str(), next = path + ".new";

    int file = open(next.c_str(), O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
    if (file < 0)
        return false;
    bool ok = true;
    for (std::size_t done = 0; ok && done < bytes.size();) {
        ssize_t n = write(file, bytes.data() + done, bytes.size() - done);
        ok = n > 0;
        done += ok ? static_cast<std::size_t>(n) : 0;
    }
    ok = ok && fsync(file) == 0;
    close(file);
    return ok && std::rename(next.c_str(), path.c_str()) == 0;
}

int main(int argc, char **argv)
{
    if (argc != 3) {
        std::cerr << "usage: deduplication FILE START\n";
        return 2;
    }
    std::string path = argv[1];
    State state{std::stol(argv[2]), {}};
    load(path, state);

    std::string client;
    long number, amount;
    while (std::cin >> client >> number >> amount) {
        auto known = state.clients.find(client);
        if (known != state.clients.end() && number <= known->second.number && !(number == known->second.number && amount != known->second.amount)) {
            const Last &last = known->second;
            if (number == last.number && amount == last.amount)
                std::cout << last.answer << std::endl;
            else
                std::cout << "refused" << std::endl;
            continue;
        }
        state.value += amount;
        state.clients[client] = {number, amount, state.value};
        if (!save(path, state)) {
            std::cerr << "the state cannot be saved\n";
            return 1;
        }
        std::cout << state.value << std::endl; // only now, when it will be known again
    }
}
