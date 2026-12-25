#include <algorithm>
#include <cerrno>
#include <chrono>
#include <cstdint>
#include <functional>
#include <iostream>
#include <optional>
#include <poll.h>
#include <queue>
#include <string>
#include <sys/timerfd.h>
#include <system_error>
#include <unistd.h>
#include <unordered_map>
#include <vector>

using Tick = std::int64_t;

class Deadlines {
    struct Entry {
        Tick tick;
        std::uint64_t order;
        std::uint64_t generation; // how often this id was set
        std::string id;

        bool operator>(const Entry &other) const
        {
            return tick != other.tick ? tick > other.tick : order > other.order;
        }
    };
    struct Live {
        Tick tick;
        std::uint64_t order;
        std::uint64_t generation;
    };

    // An entry in the middle of a heap is hard to find. So it stays there when its id moves or is cancelled, and counts
    // for nothing: only the entry with the order of the last set is alive.
    std::priority_queue<Entry, std::vector<Entry>, std::greater<>> heap;
    std::unordered_map<std::string, Live> live;
    std::uint64_t order = 0;

    bool is_live(const Entry &entry) const
    {
        const auto found = live.find(entry.id);
        return found != live.end() && found->second.generation == entry.generation;
    }

    // Begins again with the living entries when most are dead. That costs no more than the sets that made them.
    void clean_up()
    {
        if (heap.size() <= 2 * live.size() + 64)
            return;
        std::vector<Entry> entries;
        for (const auto &[id, one] : live)
            entries.push_back({one.tick, one.order, one.generation, id});
        heap = decltype(heap)(std::greater<>(), std::move(entries));
    }

public:
    void set(const std::string &id, Tick tick)
    {
        const std::uint64_t generation = live[id].generation + 1;
        live[id] = {tick, ++order, generation};
        heap.push({tick, order, generation, id});
        clean_up();
    }

    void cancel(const std::string &id)
    {
        live.erase(id);
        clean_up();
    }

    std::optional<Tick> next()
    {
        while (!heap.empty() && !is_live(heap.top()))
            heap.pop();
        if (heap.empty())
            return {};
        return heap.top().tick;
    }

    std::vector<std::string> due(Tick now)
    {
        std::vector<std::string> ids;
        while (next().value_or(now + 1) <= now) {
            ids.push_back(heap.top().id);
            live.erase(heap.top().id);
            heap.pop();
        }
        return ids;
    }
};

class Timer {
    const int timer = timerfd_create(CLOCK_MONOTONIC, TFD_NONBLOCK | TFD_CLOEXEC); // the clock of steady_clock

public:
    using Moment = std::chrono::steady_clock::time_point;

    Timer()
    {
        if (timer < 0)
            throw std::system_error(errno, std::generic_category(), "timerfd_create");
    }

    ~Timer()
    {
        close(timer);
    }

    Timer(const Timer &) = delete;
    Timer &operator=(const Timer &) = delete;

    int descriptor() const
    {
        return timer;
    }

    void set(std::optional<Moment> when)
    {
        itimerspec setting = {}; // all zeros turn the timer off
        if (when) {
            using namespace std::chrono;
            // So the moment 0 has to be another one, and it is long over like all those near it.
            const nanoseconds t = std::max(nanoseconds(1), duration_cast<nanoseconds>(when->time_since_epoch()));
            const seconds whole = floor<seconds>(t);
            setting.it_value = {.tv_sec = whole.count(), .tv_nsec = (t - whole).count()};
        }
        if (timerfd_settime(timer, TFD_TIMER_ABSTIME, &setting, nullptr) < 0)
            throw std::system_error(errno, std::generic_category(), "timerfd_settime");
    }
};

int main()
{
    using namespace std::chrono;
    const auto start = steady_clock::now();
    Deadlines deadlines;
    deadlines.set("A", 50);
    deadlines.set("B", 70);
    deadlines.set("A", 90);
    Timer timer;
    while (const auto next = deadlines.next()) {
        timer.set(start + milliseconds(*next));
        pollfd wakeup = {.fd = timer.descriptor(), .events = POLLIN, .revents = 0};
        poll(&wakeup, 1, -1);
        const Tick now = floor<milliseconds>(steady_clock::now() - start).count();
        for (const std::string &id : deadlines.due(now))
            std::cout << id << " is due after " << now << " ms\n";
    }
}
