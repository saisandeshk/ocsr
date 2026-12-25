#include <arpa/inet.h>
#include <cerrno>
#include <chrono>
#include <cstdint>
#include <fcntl.h>
#include <functional>
#include <iostream>
#include <list>
#include <map>
#include <netinet/in.h>
#include <optional>
#include <poll.h>
#include <sstream>
#include <string>
#include <string_view>
#include <sys/socket.h>
#include <system_error>
#include <unistd.h>
#include <vector>

// Three things are kept apart in both programs. An update is received when its line is complete. It is stored when the
// journal has been synced, and only then anybody hears of it. It is applied when the store has taken it over. The store
// is made from the journal alone, so that a restart leads to the same values and the same answers.

[[noreturn]] static void fail(const char *what)
{
    throw std::system_error(errno, std::generic_category(), what);
}

// ── The journal: the updates in their order, one per line ───────────────────────────────────────────────────────────

class Journal {
public:
    explicit Journal(const std::string &path) : file(open(path.c_str(), O_RDWR | O_CREAT | O_CLOEXEC, 0644))
    {
        if (file < 0)
            fail("the journal cannot be opened");
        char bytes[65536];
        off_t at = 0;
        while (ssize_t n = pread(file, bytes, sizeof bytes, at)) {
            if (n < 0)
                fail("the journal cannot be read");
            for (ssize_t i = 0; i < n; i++)
                if (bytes[i] == '\n')
                    ends.push_back(at + i + 1);
            at += n;
        }
        if (ftruncate(file, end()) != 0) // an update that was cut off
            fail("the journal cannot be repaired");
        dirty = true;
        sync();
    }

    std::uint64_t last() const { return ends.size(); }

    std::string read(std::uint64_t position) const
    {
        off_t from = position == 1 ? 0 : ends[position - 2];
        std::string text(ends[position - 1] - from - 1, '\0');
        if (pread(file, text.data(), text.size(), from) != static_cast<ssize_t>(text.size()))
            fail("the journal cannot be read");
        return text;
    }

    void append(const std::string &update)
    {
        std::string line = update + '\n';
        for (std::size_t done = 0; done < line.size();) {
            ssize_t n = pwrite(file, line.data() + done, line.size() - done, end() + done);
            if (n < 0)
                fail("the journal cannot be written");
            done += n;
        }
        ends.push_back(end() + line.size());
        dirty = true;
    }

    void sync()
    {
        if (dirty && fdatasync(file) != 0)
            fail("the journal cannot be saved");
        dirty = false;
    }

private:
    off_t end() const { return ends.empty() ? 0 : ends.back(); }

    int file;
    bool dirty;
    std::vector<off_t> ends; // where each update ends, behind its line break
};

// ── The store: what the updates lead to ─────────────────────────────────────────────────────────────────────────────

struct Update {
    std::string client;
    long number;
    std::string key;
    std::optional<std::string> value; // nothing for a delete
};

static std::optional<Update> parse(const std::string &line)
{
    std::istringstream in(line);
    Update u;
    std::string verb, value;
    if (!(in >> u.client >> u.number >> verb >> u.key))
        return {};
    in.get(); // the space
    std::getline(in, value);
    if (verb == "put" && !value.empty())
        u.value = value;
    else if (verb != "delete" || !value.empty())
        return {};
    return u;
}

struct Last {
    long number;
    std::string line;
    std::uint64_t position;
};

class Store {
public:
    // Takes over what is new in the journal.
    void follow(const Journal &journal)
    {
        while (applied < journal.last()) {
            std::string line = journal.read(++applied);
            Update u = parse(line).value();
            if (u.value)
                values[u.key] = *u.value;
            else
                values.erase(u.key);
        }
    }

    std::string get(const std::string &key) const
    {
        auto found = values.find(key);
        return found == values.end() ? "none" : "value " + found->second;
    }

    void remember(const Update &u, const std::string &line, std::uint64_t position)
    {
        clients[u.client] = {u.number, line, position};
    }

    // The last update of this client, and so the answer it got.
    const Last *last(const std::string &client) const
    {
        auto found = clients.find(client);
        return found == clients.end() ? nullptr : &found->second;
    }

private:
    std::uint64_t applied = 0;
    std::map<std::string, std::string> values;
    std::map<std::string, Last> clients;
};

// ── Connections ─────────────────────────────────────────────────────────────────────────────────────────────────────

static sockaddr_in address(int port)
{
    sockaddr_in a{};
    a.sin_family = AF_INET;
    a.sin_port = htons(port);
    a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    return a;
}

static int listen_on(int port)
{
    int s = socket(AF_INET, SOCK_STREAM | SOCK_NONBLOCK | SOCK_CLOEXEC, 0), yes = 1;
    setsockopt(s, SOL_SOCKET, SO_REUSEADDR, &yes, sizeof yes);
    sockaddr_in a = address(port);
    if (bind(s, reinterpret_cast<sockaddr *>(&a), sizeof a) != 0 || listen(s, 64) != 0)
        fail("the port cannot be used");
    return s;
}

// A socket that never waits, with what came and what still has to go.
class Connection {
public:
    explicit Connection(int s) : fd(s) { fcntl(fd, F_SETFL, fcntl(fd, F_GETFL) | O_NONBLOCK); }
    ~Connection() { close(fd); }
    Connection(const Connection &) = delete;

    pollfd place() const
    {
        return {fd, static_cast<short>((ended ? 0 : POLLIN) | (out.empty() ? 0 : POLLOUT)), 0};
    }

    void receive()
    {
        char bytes[65536];
        ssize_t n = ended ? 0 : recv(fd, bytes, sizeof bytes, 0);
        if (n > 0)
            in.append(bytes, n);
        else if (n == 0)
            ended = true;
        else if (errno != EAGAIN)
            ended = broken = true;
    }

    void send()
    {
        while (!broken && !out.empty()) {
            ssize_t n = ::send(fd, out.data(), out.size(), MSG_NOSIGNAL);
            if (n < 0) {
                broken = errno != EAGAIN;
                return;
            }
            out.erase(0, n);
        }
    }

    // One that has said everything may still wait for its answers.
    bool is_over() const { return broken || (ended && out.empty()); }

    std::string in, out;
    bool ended = false;

private:
    int fd;
    bool broken = false;
};

// Hands complete lines to a function and sends back what it returns.
class Clients {
public:
    using Answer = std::function<std::string(const std::string &line)>;
    Clients(int port, Answer a) : listener(listen_on(port)), answer(std::move(a)) {}

    void watch(std::vector<pollfd> &places) const
    {
        places.push_back({listener, POLLIN, 0});
        for (const Connection &c : all)
            places.push_back(c.place());
    }

    void hear()
    {
        for (int s; (s = accept4(listener, nullptr, nullptr, SOCK_CLOEXEC)) >= 0;)
            all.emplace_back(s);
        for (Connection &c : all) {
            c.receive();
            for (std::size_t end; (end = c.in.find('\n')) != std::string::npos; c.in.erase(0, end + 1))
                c.out += answer(c.in.substr(0, end)) + '\n';
        }
    }

    void speak()
    {
        for (Connection &c : all)
            c.send();
        all.remove_if([](const Connection &c) { return c.is_over(); });
    }

private:
    int listener;
    Answer answer;
    std::list<Connection> all;
};

// ── Messages between the two: the length, a position, and in one direction the update ───────────────────────────────

struct Message {
    std::uint64_t position;
    std::string update;
};

static void put_message(std::string &out, std::uint64_t position, const std::string &update = "")
{
    std::uint32_t length = 8 + update.size();
    for (int shift = 24; shift >= 0; shift -= 8)
        out += static_cast<char>(length >> shift);
    for (int shift = 56; shift >= 0; shift -= 8)
        out += static_cast<char>(position >> shift);
    out += update;
}

static std::optional<Message> take_message(std::string &in)
{
    auto value = [&](std::size_t at, std::size_t n) {
        std::uint64_t v = 0;
        for (std::size_t i = at; i < at + n; i++)
            v = v << 8 | static_cast<unsigned char>(in[i]);
        return v;
    };
    if (in.size() < 4 || in.size() < 4 + value(0, 4))
        return {};
    std::size_t length = value(0, 4);
    Message m{value(4, 8), in.substr(12, length - 8)};
    in.erase(0, 4 + length);
    return m;
}

// ── The two roles ───────────────────────────────────────────────────────────────────────────────────────────────────

class Primary {
public:
    Primary(int port, int peer, const std::string &path)
        : journal(path), clients(port, [this](auto &line) { return answer(line); }), listener(listen_on(peer))
    {
        store.follow(journal);
    }

    void run()
    {
        for (;;) {
            std::vector<pollfd> places = {{listener, POLLIN, 0}};
            if (follower)
                places.push_back(follower->place());
            clients.watch(places);
            if (poll(places.data(), places.size(), -1) < 0)
                fail("poll");

            clients.hear();
            journal.sync(); // once for all updates that came in together
            clients.speak();
            hear_follower();
            send_updates();
        }
    }

private:
    std::string answer(const std::string &line)
    {
        if (line.starts_with("get "))
            return store.get(line.substr(4));
        if (line == "status")
            return "stored " + std::to_string(journal.last()) + " follower " + std::to_string(confirmed);
        std::optional<Update> u = parse(line);
        if (!u)
            return "refused";
        const Last *last = store.last(u->client);
        if (last && u->number <= last->number)
            return line == last->line ? std::to_string(last->position) : "refused";
        journal.append(line);
        store.follow(journal);
        store.remember(*u, line, journal.last());
        return std::to_string(journal.last());
    }

    void hear_follower()
    {
        for (int s; (s = accept4(listener, nullptr, nullptr, SOCK_CLOEXEC)) >= 0;) {
            follower.emplace(s); // one that connects again has given up its old connection
            sent.reset();
        }
        if (!follower)
            return;
        follower->receive();
        while (auto m = take_message(follower->in)) {
            if (m->position > journal.last()) {
                std::cerr << "the follower has updates that are not in this journal\n";
                follower.reset();
                return;
            }
            confirmed = m->position;
            if (!sent)
                sent = m->position;
        }
        if (follower->ended)
            follower.reset();
    }

    // Only as much as there is room for, so that a slow follower costs neither time nor memory.
    void send_updates()
    {
        if (!follower || !sent)
            return;
        while (*sent < journal.last() && follower->out.size() < 65536) {
            ++*sent;
            put_message(follower->out, *sent, journal.read(*sent));
        }
        follower->send();
    }

    Journal journal;
    Store store;
    Clients clients;
    int listener;
    std::optional<Connection> follower;
    std::optional<std::uint64_t> sent; // to this follower. Nothing until it has said what it has.
    std::uint64_t confirmed = 0;
};

class Follower {
public:
    Follower(int port, int peer, const std::string &path)
        : journal(path), clients(port, [this](auto &line) { return answer(line); }), peer(address(peer))
    {
        store.follow(journal);
    }

    void run()
    {
        for (;;) {
            if (!primary && Clock::now() >= next_attempt)
                find_primary();
            std::vector<pollfd> places;
            if (primary)
                places.push_back(primary->place());
            clients.watch(places);
            if (poll(places.data(), places.size(), primary ? -1 : 100) < 0)
                fail("poll");

            hear_primary();
            clients.hear();
            clients.speak();
        }
    }

private:
    std::string answer(const std::string &line)
    {
        if (line.starts_with("get "))
            return store.get(line.substr(4));
        return line == "status" ? "stored " + std::to_string(journal.last()) : "refused";
    }

    void find_primary()
    {
        next_attempt = Clock::now() + std::chrono::milliseconds(100);
        int s = socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC, 0);
        if (connect(s, reinterpret_cast<sockaddr *>(&peer), sizeof peer) != 0) {
            close(s);
            return;
        }
        primary.emplace(s);
        put_message(primary->out, journal.last());
        primary->send();
    }

    void hear_primary()
    {
        if (!primary)
            return;
        primary->receive();
        bool news = false;
        while (auto m = take_message(primary->in)) {
            if (m->position == journal.last() + 1)
                journal.append(m->update);
            else if (m->position > journal.last())
                primary->ended = true; // something is missing in between
            news = true;
        }
        journal.sync();
        store.follow(journal);
        if (news)
            put_message(primary->out, journal.last());
        primary->send();
        if (primary->ended) {
            primary.reset();
            next_attempt = Clock::now() + std::chrono::milliseconds(100);
        }
    }

    Journal journal;
    Store store;
    Clients clients;
    sockaddr_in peer;
    std::optional<Connection> primary;
    using Clock = std::chrono::steady_clock;
    Clock::time_point next_attempt{};
};

int main(int argc, char **argv)
{
    std::string role = argc == 5 ? argv[1] : "";
    if (role != "primary" && role != "follower") {
        std::cerr << "usage: primary-backup primary|follower CLIENTS PEER JOURNAL\n";
        return 2;
    }
    try {
        int port = std::stoi(argv[2]), peer = std::stoi(argv[3]);
        if (role == "primary")
            Primary(port, peer, argv[4]).run();
        Follower(port, peer, argv[4]).run();
    } catch (const std::exception &e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
