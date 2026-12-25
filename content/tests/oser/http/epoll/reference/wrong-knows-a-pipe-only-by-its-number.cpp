#include <cerrno>
#include <cstdint>
#include <fcntl.h>
#include <functional>
#include <iostream>
#include <memory>
#include <poll.h>
#include <sys/epoll.h>
#include <system_error>
#include <unistd.h>
#include <unordered_map>

enum class Trigger { Level, Edge };

static std::system_error failure(const char *what)
{
    return {errno, std::generic_category(), what};
}

class Watcher {
    using Ready = std::function<void()>;

    const int epoll = epoll_create1(EPOLL_CLOEXEC);
    const std::uint32_t events;
    // A descriptor number comes back after a close. So the kernel is given a number of ours, which never does.
    std::uint64_t last = 0;
    std::unordered_map<int, std::uint64_t> watches;                  // the number of each descriptor
    std::unordered_map<std::uint64_t, std::shared_ptr<Ready>> ready; // and its function

public:
    explicit Watcher(Trigger trigger) : events(trigger == Trigger::Edge ? EPOLLIN | EPOLLET : EPOLLIN)
    {
        if (epoll < 0)
            throw failure("epoll_create1");
    }

    ~Watcher()
    {
        close(epoll);
    }

    Watcher(const Watcher &) = delete;
    Watcher &operator=(const Watcher &) = delete;

    void add(int fd, Ready function)
    {
        epoll_event event{};
        event.events = events;
        last = static_cast<std::uint64_t>(fd);
        event.data.u64 = last;
        if (epoll_ctl(epoll, EPOLL_CTL_ADD, fd, &event) < 0)
            throw failure("epoll_ctl");
        watches[fd] = last;
        ready[last] = std::make_shared<Ready>(std::move(function));
    }

    void remove(int fd)
    {
        auto watch = watches.find(fd);
        if (watch == watches.end())
            return;
        // Closing is not enough: the kernel watches the pipe behind the descriptor, and a copy may keep that open.
        epoll_ctl(epoll, EPOLL_CTL_DEL, fd, nullptr);
        ready.erase(watch->second);
        watches.erase(watch);
    }

    int wait(int milliseconds)
    {
        epoll_event batch[64];
        const int n = epoll_wait(epoll, batch, 64, milliseconds);
        if (n < 0 && errno != EINTR)
            throw failure("epoll_wait");
        int called = 0;
        for (int i = 0; i < n; i++) {
            auto found = ready.find(batch[i].data.u64);
            if (found == ready.end())
                continue; // a function before it in this batch has removed it
            const std::shared_ptr<Ready> function = found->second; // it stays, even when it removes itself
            (*function)();
            called++;
        }
        return called;
    }
};

static void compare(const char *name, Trigger trigger)
{
    int ends[2];
    if (pipe2(ends, O_NONBLOCK | O_CLOEXEC) < 0)
        throw failure("pipe2");
    Watcher watcher(trigger);
    watcher.add(ends[0], [] {});
    char bytes[10] = {};
    if (write(ends[1], bytes, 10) != 10)
        throw failure("write");
    std::cout << name << ": ten bytes, reported " << watcher.wait(0);
    if (read(ends[0], bytes, 2) != 2)
        throw failure("read");
    pollfd same = {.fd = ends[0], .events = POLLIN, .revents = 0};
    std::cout << ", eight left, reported " << watcher.wait(0) << ", by poll " << poll(&same, 1, 0) << '\n';
    watcher.remove(ends[0]);
    close(ends[0]);
    close(ends[1]);
}

int main()
{
    compare("level", Trigger::Level);
    compare("edge", Trigger::Edge);
}
