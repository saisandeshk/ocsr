#include <algorithm>
#include <arpa/inet.h>
#include <cerrno>
#include <chrono>
#include <cstdint>
#include <fcntl.h>
#include <iostream>
#include <netinet/in.h>
#include <optional>
#include <poll.h>
#include <string>
#include <string_view>
#include <sys/socket.h>
#include <system_error>
#include <thread>
#include <unistd.h>
#include <vector>

[[noreturn]] static void fail(const char *what)
{
    throw std::system_error(errno, std::generic_category(), what);
}

// The records of a file, one per line.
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
        if (ftruncate(file, end()) != 0) // a record that was cut off
            fail("the journal cannot be repaired");
        sync();
    }

    std::uint64_t last() const { return ends.size(); }

    std::string read(std::uint64_t number) const
    {
        off_t from = number == 1 ? 0 : ends[number - 2];
        std::string text(ends[number - 1] - from - 1, '\0');
        if (pread(file, text.data(), text.size(), from) != static_cast<ssize_t>(text.size()))
            fail("the journal cannot be read");
        return text;
    }

    void append(std::string_view record)
    {
        std::string line = std::string(record) + '\n';
        for (std::size_t done = 0; done < line.size();) {
            ssize_t n = pwrite(file, line.data() + done, line.size() - done, end() + done);
            if (n < 0)
                fail("the journal cannot be written");
            done += n;
        }
        ends.push_back(end() + line.size());
    }

    // Only what was appended before this returns is stored.
    void sync()
    {
        if (fdatasync(file) != 0)
            fail("the journal cannot be saved");
    }

private:
    off_t end() const { return ends.empty() ? 0 : ends.back(); }

    int file;
    std::vector<off_t> ends; // where each record ends, behind its line break
};

struct Message {
    std::uint64_t number;
    std::string text;
};

static std::string encode(std::uint64_t number, std::string_view text = "")
{
    std::string bytes;
    std::uint32_t length = 8 + text.size();
    for (int shift = 24; shift >= 0; shift -= 8)
        bytes += static_cast<char>(length >> shift);
    for (int shift = 56; shift >= 0; shift -= 8)
        bytes += static_cast<char>(number >> shift);
    return bytes.append(text);
}

// Makes messages out of the bytes of a stream, however they come.
class Decoder {
public:
    void feed(const char *bytes, std::size_t n) { waiting.append(bytes, n); }

    // The next complete message. Throws when the other side does not follow the rules.
    std::optional<Message> next()
    {
        if (waiting.size() < 4)
            return {};
        std::uint64_t length = value(0, 4);
        if (length < 8 || length > 8 + 1000)
            throw std::runtime_error("a message cannot have this length");
        if (waiting.size() < 4 + length)
            return {};
        Message m{value(4, 8), waiting.substr(12, length - 8)};
        waiting.erase(0, 4 + length);
        return m;
    }

private:
    std::uint64_t value(std::size_t at, std::size_t n) const
    {
        std::uint64_t v = 0;
        for (std::size_t i = at; i < at + n; i++)
            v = v << 8 | static_cast<unsigned char>(waiting[i]);
        return v;
    }

    std::string waiting;
};

static sockaddr_in address(int port)
{
    sockaddr_in a{};
    a.sin_family = AF_INET;
    a.sin_port = htons(port);
    a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    return a;
}

// What the primary knows about the follower that is connected.
struct Follower {
    int socket;
    Decoder in{};
    std::string out{};                  // what the socket has not taken yet
    std::optional<std::uint64_t> sent{}; // up to this record. Nothing until it has said what it has.
};

class Primary {
public:
    Primary(int port, const std::string &path) : journal(path), listener(socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC, 0))
    {
        int yes = 1;
        setsockopt(listener, SOL_SOCKET, SO_REUSEADDR, &yes, sizeof yes);
        sockaddr_in a = address(port);
        if (bind(listener, reinterpret_cast<sockaddr *>(&a), sizeof a) != 0 || listen(listener, 8) != 0)
            fail("the port cannot be used");
    }

    void run()
    {
        for (;;) {
            // poll leaves out a place whose number is negative.
            short wanted = follower && !follower->out.empty() ? POLLIN | POLLOUT : POLLIN;
            int peer = follower ? follower->socket : -1;
            pollfd places[] = {{input, POLLIN, 0}, {listener, POLLIN, 0}, {peer, wanted, 0}};
            if (poll(places, 3, -1) < 0)
                fail("poll");
            if (places[0].revents)
                take_records();
            if (places[2].revents & (POLLIN | POLLHUP | POLLERR))
                hear();
            if (places[1].revents)
                accept_follower();
            if (follower)
                send_records();
        }
    }

private:
    void take_records()
    {
        char bytes[65536];
        ssize_t n = read(input, bytes, sizeof bytes);
        if (n <= 0) {
            input = -1;
            return;
        }
        typed.append(bytes, n);
        std::size_t from = 0;
        for (std::size_t end; (end = typed.find('\n', from)) != std::string::npos; from = end + 1)
            journal.append(std::string_view(typed).substr(from, end - from));
        typed.erase(0, from);
        journal.sync();
    }

    // A follower that connects again has given up its old connection, even when nobody has told us.
    void accept_follower()
    {
        int s = accept4(listener, nullptr, nullptr, SOCK_NONBLOCK | SOCK_CLOEXEC);
        if (s < 0)
            return;
        leave();
        follower = Follower{s};
    }

    void hear()
    {
        char bytes[4096];
        ssize_t n = recv(follower->socket, bytes, sizeof bytes, 0);
        if (n < 0 && errno == EAGAIN)
            return;
        if (n <= 0)
            return leave();
        follower->in.feed(bytes, n);
        try {
            while (auto m = follower->in.next()) {
                if (m->number > journal.last())
                    throw std::runtime_error("the follower has records that are not in this journal");
                if (!follower->sent)
                    follower->sent = std::max(m->number, sent);
                if (m->number > confirmed)
                    std::cout << (confirmed = m->number) << std::endl;
            }
        } catch (const std::runtime_error &e) {
            std::cerr << e.what() << '\n';
            leave();
        }
    }

    // Only as much as there is room for, so that a slow follower costs neither time nor memory.
    void send_records()
    {
        std::string &out = follower->out;
        for (;;) {
            while (follower->sent && *follower->sent < journal.last() && out.size() < 65536) {
                std::uint64_t next = sent = ++*follower->sent;
                out += encode(next, journal.read(next));
            }
            if (out.empty())
                return;
            ssize_t n = send(follower->socket, out.data(), out.size(), MSG_NOSIGNAL);
            if (n < 0 && errno != EAGAIN)
                return leave();
            if (n < 0)
                return;
            out.erase(0, n);
        }
    }

    void leave()
    {
        if (follower)
            close(follower->socket);
        follower.reset();
    }

    Journal journal;
    int listener, input = STDIN_FILENO;
    std::string typed; // the beginning of a line
    std::optional<Follower> follower;
    std::uint64_t confirmed = 0, sent = 0;
};

static bool send_all(int s, std::string_view bytes)
{
    while (!bytes.empty()) {
        ssize_t n = send(s, bytes.data(), bytes.size(), MSG_NOSIGNAL);
        if (n < 0)
            return false;
        bytes.remove_prefix(n);
    }
    return true;
}

static void follow(int s, Journal &journal)
{
    Decoder in;
    char bytes[65536];
    for (bool news = true;;) {
        if (news) {
            journal.sync(); // nothing is said that a crash could take back
            if (!send_all(s, encode(journal.last())))
                return;
        }
        ssize_t n = recv(s, bytes, sizeof bytes, 0);
        if (n <= 0)
            return;
        in.feed(bytes, n);
        news = false;
        while (auto m = in.next()) {
            if (m->number > journal.last() + 1)
                return; // something is missing in between
            if (m->number == journal.last() + 1)
                journal.append(m->text);
            news = true;
        }
    }
}

static void run_follower(int port, const std::string &path)
{
    Journal journal(path);
    sockaddr_in a = address(port);
    for (;;) {
        int s = socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC, 0);
        if (s < 0)
            fail("socket");
        try {
            if (connect(s, reinterpret_cast<sockaddr *>(&a), sizeof a) == 0)
                follow(s, journal);
        } catch (const std::system_error &) {
            throw; // the journal cannot be trusted any more
        } catch (const std::runtime_error &e) {
            std::cerr << e.what() << '\n';
        }
        close(s);
        std::this_thread::sleep_for(std::chrono::milliseconds(100));
    }
}

int main(int argc, char **argv)
{
    std::string role = argc == 4 ? argv[1] : "";
    try {
        if (role == "primary")
            Primary(std::stoi(argv[2]), argv[3]).run();
        if (role == "follower")
            run_follower(std::stoi(argv[2]), argv[3]);
    } catch (const std::exception &e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
    std::cerr << "usage: journal-replication primary|follower PORT JOURNAL\n";
    return 2;
}
