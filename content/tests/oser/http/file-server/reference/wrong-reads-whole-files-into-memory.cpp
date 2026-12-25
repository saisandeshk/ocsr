// tinyhttp: one loop for all sockets, and two workers for the files.
#include <algorithm>
#include <arpa/inet.h>
#include <cerrno>
#include <chrono>
#include <condition_variable>
#include <csignal>
#include <cstdint>
#include <cstdlib>
#include <deque>
#include <fcntl.h>
#include <functional>
#include <iostream>
#include <mutex>
#include <netinet/in.h>
#include <optional>
#include <queue>
#include <string>
#include <string_view>
#include <sys/epoll.h>
#include <sys/eventfd.h>
#include <sys/sendfile.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/timerfd.h>
#include <system_error>
#include <thread>
#include <unistd.h>
#include <unordered_map>
#include <utility>
#include <vector>

using Clock = std::chrono::steady_clock;

constexpr std::size_t most_request = 8192; // bytes
constexpr std::size_t most_jobs = 64;
constexpr std::size_t most_clients = 400;  // each may have a socket and a file open
constexpr off_t most_at_once = 1 << 20;    // bytes for one client, before the others have their turn

struct Page {
    std::string_view route, file, type;
};

constexpr Page pages[] = {
    {"/", "site/index.html", "text/html"},
    {"/style.css", "site/style.css", "text/css"},
    {"/logo.png", "site/logo.png", "image/png"},
};

static int check(long result, const char *what)
{
    if (result < 0)
        throw std::system_error(errno, std::generic_category(), what);
    return static_cast<int>(result);
}

// A descriptor and its owner.
class Descriptor {
    int fd = -1;

public:
    Descriptor() = default;
    explicit Descriptor(int number) : fd(number) {}
    Descriptor(Descriptor &&other) noexcept : fd(std::exchange(other.fd, -1)) {}
    ~Descriptor()
    {
        if (fd >= 0)
            close(fd);
    }

    Descriptor &operator=(Descriptor &&other) noexcept
    {
        Descriptor old(std::exchange(fd, std::exchange(other.fd, -1)));
        return *this;
    }

    int get() const
    {
        return fd;
    }
};

// ---- Requests ----

struct Request {
    bool head = false, close = false;
    std::string target;
};

enum class Parse { More, Done, Bad };

static bool same_word(std::string_view a, std::string_view b)
{
    return std::ranges::equal(a, b, [](unsigned char x, unsigned char y) { return std::tolower(x) == std::tolower(y); });
}

// Takes the next request out of the bytes that have come. What follows it stays there.
static Parse take_request(std::string &input, Request &request)
{
    const std::size_t end = input.find("\r\n\r\n");
    if (end == std::string::npos)
        return input.size() < most_request ? Parse::More : Parse::Bad;
    if (end + 4 > most_request)
        return Parse::Bad;
    std::string_view rest(input.data(), end + 2);
    const auto next_line = [&rest] {
        const std::string_view line = rest.substr(0, rest.find("\r\n"));
        rest.remove_prefix(line.size() + 2);
        return line;
    };

    const std::string_view first = next_line();
    const std::size_t a = first.find(' '), b = first.rfind(' ');
    if (a == std::string_view::npos || a == b)
        return Parse::Bad;
    const std::string_view method = first.substr(0, a), target = first.substr(a + 1, b - a - 1);
    if ((method != "GET" && method != "HEAD") || !target.starts_with('/') || target.contains(' ') || first.substr(b + 1) != "HTTP/1.1")
        return Parse::Bad;
    request = {.head = method == "HEAD", .close = false, .target = std::string(target)};

    int hosts = 0;
    while (!rest.empty()) {
        const std::string_view line = next_line();
        const std::size_t colon = line.find(':');
        const std::string_view name = line.substr(0, colon);
        if (colon == std::string_view::npos || name.empty() || name.find_first_of(" \t") != std::string_view::npos)
            return Parse::Bad;
        std::string_view value = line.substr(colon + 1);
        value.remove_prefix(std::min(value.find_first_not_of(" \t"), value.size()));
        value = value.substr(0, value.find_last_not_of(" \t") + 1);
        if (same_word(name, "host")) {
            hosts++;
            if (value.empty())
                return Parse::Bad;
        } else if (same_word(name, "content-length") || same_word(name, "transfer-encoding")) {
            return Parse::Bad;
        } else if (same_word(name, "connection") && same_word(value, "close")) {
            request.close = true;
        }
    }
    if (hosts != 1)
        return Parse::Bad;
    input.erase(0, end + 4); // the last use of all views above was before this
    return Parse::Done;
}

// ---- Files: opened by workers, because that can take long ----

struct Job {
    std::uint64_t client; // its identity, not its descriptor: that number may belong to another client by the end of the job
    const Page *page;
};

struct Opened {
    Job job;
    Descriptor file; // none when it is not there
    off_t size = 0;
};

class Workers {
    std::size_t in_hand = 0; // only the loop uses this
    const Descriptor event;
    std::mutex lock;
    std::condition_variable_any more;
    std::deque<Job> waiting;
    std::vector<Opened> done;
    std::vector<std::jthread> threads; // the last member: they begin when the rest is there, and end before it goes

    static Opened open_file(const Job &job)
    {
        Opened opened = {.job = job, .file = Descriptor(open(job.page->file.data(), O_RDONLY | O_CLOEXEC)), .size = 0};
        struct stat about;
        if (opened.file.get() < 0 || fstat(opened.file.get(), &about) < 0 || !S_ISREG(about.st_mode))
            return {.job = job, .file = {}, .size = 0};
        opened.size = about.st_size;
        posix_fadvise(opened.file.get(), 0, 0, POSIX_FADV_WILLNEED); // so that the loop seldom waits for the disk
        return opened;
    }

    void work(const std::stop_token &stop)
    {
        std::unique_lock held(lock);
        while (more.wait(held, stop, [&] { return !waiting.empty(); })) {
            const Job job = waiting.front();
            waiting.pop_front();
            held.unlock();
            Opened opened = open_file(job);
            held.lock();
            done.push_back(std::move(opened));
            const std::uint64_t one = 1;
            check(write(event.get(), &one, sizeof one), "eventfd");
        }
    }

public:
    Workers() : event(check(eventfd(0, EFD_NONBLOCK | EFD_CLOEXEC), "eventfd"))
    {
        for (int i = 0; i < 2; i++)
            threads.emplace_back([this](const std::stop_token &stop) { work(stop); });
    }

    // Readable when a job is done.
    int descriptor() const
    {
        return event.get();
    }

    // False when too many jobs are waiting. The loop never waits for the workers.
    bool submit(const Job &job)
    {
        if (in_hand == most_jobs)
            return false;
        in_hand++;
        {
            const std::lock_guard held(lock);
            waiting.push_back(job);
        }
        more.notify_one();
        return true;
    }

    std::vector<Opened> take()
    {
        std::uint64_t count; // first the counter and then the results: what comes in between rings once more
        if (read(event.get(), &count, sizeof count) < 0 && errno != EAGAIN)
            check(-1, "eventfd");
        const std::lock_guard held(lock);
        in_hand -= done.size();
        return std::exchange(done, {});
    }
};

// ---- Clients ----

struct Client {
    Descriptor socket;
    std::uint32_t events = 0; // that epoll watches for
    std::string input;        // bytes that are no answered request yet
    Request request;          // the one that is being answered

    // What is left of the answer: the head, or a short text, and then this part of the file.
    std::string output;
    Descriptor file;
    off_t at = 0, left = 0;

    bool waits = false;    // for a worker
    bool last = false;     // there is no answer after this one
    bool finished = false; // the client sends nothing more
    bool lingers = false;  // everything is sent, and we read only until the client has closed too

    std::optional<Clock::time_point> deadline; // a new one is always later than the one before
    bool in_heap = false;
};

class Server {
    enum : std::uint64_t { Listener, Workdone, Timer, First }; // identities. Those of the clients come after them

    const std::chrono::milliseconds patience;
    const Descriptor epoll, listener, timer;
    Workers workers;
    std::uint64_t next = First;
    std::unordered_map<std::uint64_t, Client> clients;

    // The deadlines. A client has at most one entry, which is moved on when its time has come and the client has a later
    // deadline by then. So the heap is never larger than the number of clients that were there lately.
    using Entry = std::pair<Clock::time_point, std::uint64_t>;
    std::priority_queue<Entry, std::vector<Entry>, std::greater<>> heap;

    void watch(int operation, int fd, std::uint64_t identity, std::uint32_t events) const
    {
        epoll_event event = {.events = events, .data = {.u64 = identity}};
        check(epoll_ctl(epoll.get(), operation, fd, &event), "epoll_ctl");
    }

    static Descriptor listen_at(std::uint16_t port)
    {
        Descriptor socket(check(::socket(AF_INET, SOCK_STREAM | SOCK_NONBLOCK | SOCK_CLOEXEC, 0), "socket"));
        const int yes = 1;
        check(setsockopt(socket.get(), SOL_SOCKET, SO_REUSEADDR, &yes, sizeof yes), "setsockopt");
        sockaddr_in address = {};
        address.sin_family = AF_INET;
        address.sin_port = htons(port);
        address.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
        check(bind(socket.get(), reinterpret_cast<sockaddr *>(&address), sizeof address), "bind");
        check(listen(socket.get(), SOMAXCONN), "listen");
        return socket;
    }

    static void answer(Client &c, std::string_view status, std::string_view type, off_t length)
    {
        c.output = "HTTP/1.1 " + std::string(status) + "\r\nContent-Type: " + std::string(type) + "\r\nContent-Length: " + std::to_string(length) + (c.last ? "\r\nConnection: close" : "") + "\r\n\r\n";
    }

    static void refuse(Client &c, std::string_view status)
    {
        answer(c, status, "text/plain", static_cast<off_t>(status.size()) + 1);
        if (!c.request.head)
            (c.output += status) += '\n';
    }

    void begin(std::uint64_t identity, Client &c)
    {
        c.last = c.request.close;
        const auto page = std::ranges::find(pages, c.request.target, &Page::route);
        if (page == std::end(pages)) {
            refuse(c, "404 Not Found");
        } else if (!workers.submit({identity, page})) {
            refuse(c, "503 Service Unavailable");
        } else {
            c.waits = true;
            c.deadline.reset(); // this time is ours, not the client's
        }
    }

    void opened(Opened result)
    {
        const auto found = clients.find(result.job.client);
        if (found == clients.end())
            return; // it has gone, and the file is closed with the result
        Client &c = found->second;
        c.waits = false;
        c.deadline = Clock::now() + patience;
        if (result.file.get() < 0) {
            refuse(c, "404 Not Found");
        } else {
            answer(c, "200 OK", result.job.page->type, result.size);
            if (!c.request.head) {
                const std::size_t head = c.output.size();
                c.output.resize(head + static_cast<std::size_t>(result.size));
                for (std::size_t at = head; at < c.output.size();) {
                    const ssize_t n = read(result.file.get(), c.output.data() + at, c.output.size() - at);
                    if (n <= 0)
                        return drop(found->first);
                    at += static_cast<std::size_t>(n);
                }
            }
        }
        go_on(found->first, c);
    }

    enum class Sent { All, Part, Broken };

    Sent send_some(Client &c) const
    {
        for (off_t room = most_at_once; !c.output.empty() || c.left > 0;) {
            if (room <= 0)
                return Sent::Part;
            ssize_t n;
            if (!c.output.empty())
                n = send(c.socket.get(), c.output.data(), c.output.size(), c.left > 0 ? MSG_MORE : 0);
            else
                n = sendfile(c.socket.get(), c.file.get(), &c.at, static_cast<std::size_t>(std::min(c.left, room)));
            if (n < 0 && errno == EAGAIN)
                return Sent::Part;
            if (n <= 0)
                return Sent::Broken; // 0: the file is shorter now than we have promised
            if (!c.output.empty())
                c.output.erase(0, static_cast<std::size_t>(n));
            else
                c.left -= n;
            room -= n;
            c.deadline = Clock::now() + patience;
        }
        return Sent::All;
    }

    // Does everything that is possible for this client now, and then watches for what it needs next. A client that is
    // done with goes away here.
    void go_on(std::uint64_t identity, Client &c)
    {
        std::uint32_t needs = 0; // while it waits for a worker, nothing: more requests stay in its socket
        while (!c.waits && !needs) {
            if (!c.output.empty() || c.left > 0) {
                const Sent sent = send_some(c);
                if (sent == Sent::Broken)
                    return drop(identity);
                if (sent == Sent::Part) {
                    needs = EPOLLOUT;
                } else {
                    c.file = {};
                    if (c.last) {
                        // To close with unread bytes would break the connection off, and the answer could be lost.
                        shutdown(c.socket.get(), SHUT_WR);
                        c.lingers = true;
                    }
                }
            } else if (c.lingers) {
                c.input.clear();
                if (c.finished)
                    return drop(identity);
                needs = EPOLLIN;
            } else {
                switch (take_request(c.input, c.request)) {
                case Parse::More:
                    if (c.finished)
                        return drop(identity);
                    needs = EPOLLIN;
                    break;
                case Parse::Bad:
                    c.last = true;
                    c.request = {};
                    refuse(c, "400 Bad Request");
                    break;
                case Parse::Done:
                    begin(identity, c);
                }
            }
        }
        if (c.events != needs)
            watch(EPOLL_CTL_MOD, c.socket.get(), identity, c.events = needs);
        if (c.deadline && !c.in_heap) {
            heap.emplace(*c.deadline, identity);
            c.in_heap = true;
        }
    }

    void drop(std::uint64_t identity)
    {
        if (clients.size() == most_clients)
            watch(EPOLL_CTL_MOD, listener.get(), Listener, EPOLLIN);
        clients.erase(identity); // closes the socket, and epoll forgets it
    }

    void accept_all()
    {
        while (clients.size() < most_clients) {
            Descriptor socket(accept4(listener.get(), nullptr, nullptr, SOCK_NONBLOCK | SOCK_CLOEXEC));
            if (socket.get() < 0)
                return; // nobody more, or one that has gone already
            const std::uint64_t identity = next++;
            Client &c = clients[identity];
            c.socket = std::move(socket);
            c.deadline = Clock::now() + patience;
            watch(EPOLL_CTL_ADD, c.socket.get(), identity, 0);
            go_on(identity, c);
        }
        watch(EPOLL_CTL_MOD, listener.get(), Listener, 0); // the others wait in the queue of the kernel
    }

    void socket_event(std::uint64_t identity, std::uint32_t events)
    {
        const auto found = clients.find(identity);
        if (found == clients.end())
            return; // it went away earlier in this batch
        Client &c = found->second;
        if (events & (EPOLLERR | EPOLLHUP))
            return drop(identity);
        if (events & EPOLLIN) {
            char bytes[16384];
            const ssize_t n = recv(c.socket.get(), bytes, sizeof bytes, 0);
            if (n > 0)
                c.input.append(bytes, static_cast<std::size_t>(n));
            else if (n == 0)
                c.finished = true;
            else if (errno != EAGAIN)
                return drop(identity);
        }
        go_on(identity, c);
    }

    void close_the_late()
    {
        const auto now = Clock::now();
        while (!heap.empty() && heap.top().first <= now) {
            const std::uint64_t identity = heap.top().second;
            heap.pop();
            const auto found = clients.find(identity);
            if (found == clients.end())
                continue;
            Client &c = found->second;
            c.in_heap = false;
            if (!c.deadline)
                continue;
            if (*c.deadline <= now) {
                drop(identity);
            } else {
                heap.emplace(*c.deadline, identity);
                c.in_heap = true;
            }
        }
    }

    void set_timer() const
    {
        itimerspec setting = {};
        if (!heap.empty()) {
            using namespace std::chrono;
            const nanoseconds t = heap.top().first.time_since_epoch();
            setting.it_value = {.tv_sec = floor<seconds>(t).count(), .tv_nsec = (t % seconds(1)).count()};
        }
        check(timerfd_settime(timer.get(), TFD_TIMER_ABSTIME, &setting, nullptr), "timerfd_settime");
    }

public:
    Server(std::uint16_t port, std::chrono::milliseconds limit)
        : patience(limit), epoll(check(epoll_create1(EPOLL_CLOEXEC), "epoll_create1")), listener(listen_at(port)), timer(check(timerfd_create(CLOCK_MONOTONIC, TFD_NONBLOCK | TFD_CLOEXEC), "timerfd_create"))
    {
        watch(EPOLL_CTL_ADD, listener.get(), Listener, EPOLLIN);
        watch(EPOLL_CTL_ADD, workers.descriptor(), Workdone, EPOLLIN);
        watch(EPOLL_CTL_ADD, timer.get(), Timer, EPOLLIN);
    }

    [[noreturn]] void run()
    {
        for (;;) {
            epoll_event batch[64];
            const int n = epoll_wait(epoll.get(), batch, 64, -1);
            if (n < 0 && errno != EINTR)
                check(n, "epoll_wait");
            for (int i = 0; i < n; i++) {
                switch (batch[i].data.u64) {
                case Listener:
                    accept_all();
                    break;
                case Workdone:
                    for (Opened &result : workers.take())
                        opened(std::move(result));
                    break;
                case Timer:
                    break; // it has done its work: to wake us
                default:
                    socket_event(batch[i].data.u64, batch[i].events);
                }
            }
            close_the_late();
            set_timer(); // which makes it quiet again too
        }
    }
};

int main(int argc, char **argv)
{
    if (argc != 3) {
        std::cerr << "usage: tinyhttp PORT MILLISECONDS\n";
        return 2;
    }
    std::signal(SIGPIPE, SIG_IGN); // a client may go away while we send: then send says so
    try {
        Server(static_cast<std::uint16_t>(std::atoi(argv[1])), std::chrono::milliseconds(std::atoi(argv[2]))).run();
    } catch (const std::exception &e) {
        std::cerr << "tinyhttp: " << e.what() << '\n';
        return 1;
    }
}
