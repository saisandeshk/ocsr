#include <cstdlib>
#include <deque>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

struct task {
    std::string name;
    int arrival;
    std::vector<int> parts; // ticks to run, to sleep, to run, ...
    std::size_t part = 0;
    int ready_at = 0, left = 0; // when it arrives or wakes next, and how long it runs then
    bool low = false;
    int used = 0; // ticks of its turn
    int started = -1, finished = -1;
};

constexpr int TURN = 2;

static void simulate(std::vector<task> &tasks, int boost)
{
    std::deque<task *> upper, lower;
    std::size_t unfinished = tasks.size();
    task *moving = nullptr; // its turn ended with the last tick
    task *last = nullptr;
    for (int tick = 0; unfinished > 0; tick++) {
        for (task &t : tasks) {
            if (t.ready_at == tick) {
                (t.low ? lower : upper).push_back(&t);
            }
        }
        if (moving) {
            lower.push_back(moving);
            moving = nullptr;
        }
        if (tick % boost == 0) {
            upper.insert(upper.end(), lower.begin(), lower.end());
            lower.clear();
            for (task &t : tasks) {
                t.low = false;
                t.used = 0;
            }
        }
        std::cout << (tick > 0 ? " " : "");
        std::deque<task *> &queue = upper.empty() ? lower : upper;
        if (queue.empty()) {
            std::cout << "-";
            continue;
        }
        if (&queue == &upper && last && !lower.empty() && last == lower.front()) {
            lower.pop_front();
            lower.push_back(last);
            last->used = 0;
        }
        task &t = *queue.front();
        last = &t;
        std::cout << t.name;
        if (t.started < 0) {
            t.started = tick;
        }
        bool over = ++t.used == TURN;
        bool ready = --t.left > 0;
        if (over) {
            t.low = true;
            t.used = 0;
        }
        if (over || !ready) {
            queue.pop_front();
        }
        if (ready) {
            moving = over ? &t : nullptr;
        } else if (t.part + 1 < t.parts.size()) {
            t.ready_at = tick + 1 + t.parts[t.part + 1];
            t.part += 2;
            t.left = t.parts[t.part];
        } else {
            t.finished = tick + 1;
            unfinished--;
        }
    }
    std::cout << "\n";
}

int main(int argc, char **argv)
{
    int boost = argc == 2 ? std::atoi(argv[1]) : 0;
    if (boost < 1) {
        std::cerr << "usage: feedback <boost>\n";
        return 2;
    }
    std::vector<task> tasks;
    for (std::string line; std::getline(std::cin, line);) {
        std::istringstream in(line);
        task t;
        in >> t.name >> t.arrival;
        for (int ticks; in >> ticks;) {
            t.parts.push_back(ticks);
        }
        if (t.parts.size() % 2 == 0) {
            std::cerr << "feedback: a task ends with running: " << line << "\n";
            return 1;
        }
        t.ready_at = t.arrival;
        t.left = t.parts[0];
        tasks.push_back(t);
    }
    simulate(tasks, boost);
    for (const task &t : tasks) {
        std::cout << t.name << " response " << t.started - t.arrival << " turnaround " << t.finished - t.arrival << "\n";
    }
}
