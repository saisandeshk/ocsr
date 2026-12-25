#include <cstddef>
#include <deque>
#include <iostream>
#include <limits>
#include <string>
#include <utility>
#include <vector>

struct event {
    int time;
    int id;
};

class event_heap {
public:
    bool empty() const
    {
        return items.empty();
    }

    const event &first() const
    {
        return items.front().what;
    }

    void add(event e)
    {
        items.push_back({ e, added++ });
        for (std::size_t i = items.size() - 1; i > 0 && earlier(i, (i - 1) / 2); i = (i - 1) / 2) {
            std::swap(items[i], items[(i - 1) / 2]);
        }
    }

    event take()
    {
        event taken = first();
        items.front() = items.back();
        items.pop_back();
        for (std::size_t i = 0;;) {
            std::size_t least = i;
            for (std::size_t child = 2 * i + 1; child <= 2 * i + 2 && child < items.size(); child++) {
                if (earlier(child, least)) {
                    least = child;
                }
            }
            if (least == i) {
                return taken;
            }
            std::swap(items[i], items[least]);
            i = least;
        }
    }

private:
    struct item {
        event what;
        long number; // decides between equal times
    };
    std::vector<item> items;
    long added = 0;

    bool earlier(std::size_t a, std::size_t b) const
    {
        const item &x = items[a], &y = items[b];
        return x.what.time != y.what.time ? x.what.time < y.what.time : x.number < y.number;
    }
};

struct task {
    std::string name;
    int arrival, burst;
    int started = -1, finished = 0;
};

// Lets the tasks run and prints who runs at each tick. First come, first served is a turn without an end.
static void simulate(std::vector<task> &tasks, int turn)
{
    event_heap arrivals;
    std::vector<int> left;
    for (std::size_t i = 0; i < tasks.size(); i++) {
        arrivals.add({ tasks[i].arrival, int(i) });
        left.push_back(tasks[i].burst);
    }
    std::deque<int> ready;
    int running = -1, used = 0;
    for (int tick = 0;; tick++) {
        while (!arrivals.empty() && arrivals.first().time == tick) {
            ready.push_back(arrivals.take().id);
        }
        if (running >= 0 && used == turn) {
            ready.push_back(running);
            running = -1;
        }
        if (running < 0 && !ready.empty()) {
            running = ready.front();
            ready.pop_front();
            used = used == turn ? 0 : used;
        }
        if (running < 0 && arrivals.empty()) {
            std::cout << "\n";
            return;
        }
        std::cout << (tick > 0 ? " " : "") << (running < 0 ? "-" : tasks[running].name);
        if (running < 0) {
            continue;
        }
        task &t = tasks[running];
        if (t.started < 0) {
            t.started = tick;
        }
        used++;
        if (--left[running] == 0) {
            t.finished = tick + 1;
            running = -1;
        }
    }
}

int main(int argc, char **argv)
{
    std::vector<std::string> args(argv + 1, argv + argc);
    int turn = 0;
    if (args.size() == 1 && args[0] == "fcfs") {
        turn = std::numeric_limits<int>::max();
    } else if (args.size() == 2 && args[0] == "rr") {
        turn = std::atoi(args[1].c_str());
    }
    if (turn < 1) {
        std::cerr << "usage: schedule fcfs | rr <ticks>\n";
        return 2;
    }
    std::vector<task> tasks;
    task t;
    while (std::cin >> t.name >> t.arrival >> t.burst) {
        tasks.push_back(t);
    }
    simulate(tasks, turn);
    for (const task &x : tasks) {
        std::cout << x.name << " response " << x.started - x.arrival << " turnaround " << x.finished - x.arrival << "\n";
    }
}
