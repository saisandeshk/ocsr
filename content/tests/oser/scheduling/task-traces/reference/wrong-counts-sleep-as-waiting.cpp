#include <algorithm>
#include <cstdlib>
#include <deque>
#include <fstream>
#include <iostream>
#include <memory>
#include <sstream>
#include <string>
#include <vector>

// Decides who runs. Tasks are numbers here: what they do and when they wake is the simulator's business.
class policy {
public:
    virtual ~policy() = default;
    virtual void join(int task) = 0; // it arrives or wakes
    virtual void begin(int tick) = 0; // everybody who arrives or wakes at this tick has joined
    virtual int choose() const = 0; // -1 when nobody is ready
    virtual void ran(bool ready) = 0; // the chosen task ran for a tick. Is it ready to go on?
};

class round_robin : public policy {
public:
    explicit round_robin(int turn) : turn(turn) {}

    void join(int task) override
    {
        queue.push_back(task);
    }

    void begin(int) override
    {
        if (over) {
            queue.push_back(queue.front());
            queue.pop_front();
            over = false;
        }
    }

    int choose() const override
    {
        return queue.empty() ? -1 : queue.front();
    }

    void ran(bool ready) override
    {
        used++;
        over = ready && used == turn;
        if (!ready) {
            queue.pop_front();
        }
        if (!ready || over) {
            used = 0;
        }
    }

private:
    std::deque<int> queue; // the first one is running
    int turn, used = 0;
    bool over = false;
};

class feedback : public policy {
public:
    feedback(int boost, std::size_t tasks) : boost(boost), states(tasks) {}

    void join(int task) override
    {
        (states[task].low ? lower : upper).push_back(task);
    }

    void begin(int tick) override
    {
        if (moving >= 0) {
            lower.push_back(moving);
            moving = -1;
        }
        if (tick % boost == 0) {
            upper.insert(upper.end(), lower.begin(), lower.end());
            lower.clear();
            std::ranges::fill(states, state{});
        }
    }

    int choose() const override
    {
        return !upper.empty() ? upper.front() : !lower.empty() ? lower.front() : -1;
    }

    void ran(bool ready) override
    {
        std::deque<int> &queue = upper.empty() ? lower : upper;
        int task = queue.front();
        bool over = ++states[task].used == 2;
        if (over) {
            states[task] = { true, 0 };
        }
        if (over || !ready) {
            queue.pop_front();
        }
        if (over && ready) {
            moving = task;
        }
    }

private:
    struct state {
        bool low = false;
        int used = 0;
    };
    int boost, moving = -1;
    std::vector<state> states;
    std::deque<int> upper, lower;
};

struct task {
    std::string name;
    int ready_at; // when it arrives or wakes next
    std::vector<int> parts; // ticks to run, to sleep, to run, ...
    std::size_t part = 0;
    int waited = 0, finished = 0;
    bool ready = false;
};

static void simulate(std::vector<task> &tasks, policy &p)
{
    int tick = 0, idle = 0;
    for (std::size_t unfinished = tasks.size(); unfinished > 0; tick++) {
        for (std::size_t i = 0; i < tasks.size(); i++) {
            if (!tasks[i].finished && tasks[i].ready_at == tick) {
                tasks[i].ready = true;
                p.join(int(i));
            }
        }
        p.begin(tick);
        int chosen = p.choose();
        for (std::size_t i = 0; i < tasks.size(); i++) {
            bool sleeps = tasks[i].part > 0 && !tasks[i].ready && !tasks[i].finished;
            tasks[i].waited += (tasks[i].ready || sleeps) && int(i) != chosen;
        }
        std::cout << (tick > 0 ? " " : "") << (chosen < 0 ? "-" : tasks[chosen].name);
        if (chosen < 0) {
            idle++;
            continue;
        }
        task &t = tasks[chosen];
        t.ready = --t.parts[t.part] > 0;
        if (!t.ready && t.part + 1 == t.parts.size()) {
            t.finished = tick + 1;
            unfinished--;
        } else if (!t.ready) {
            t.ready_at = tick + 1 + t.parts[t.part + 1];
            t.part += 2;
        }
        p.ran(t.ready);
    }
    std::cout << "\n";
    for (const task &t : tasks) {
        std::cout << t.name << " waited " << t.waited << " finished " << t.finished << "\n";
    }
    std::cout << "running " << tick - idle << " idle " << idle << "\n";
}

static bool read_tasks(const std::string &path, std::vector<task> &tasks)
{
    std::ifstream file(path);
    if (!file) {
        std::cerr << "schedsim: cannot read " << path << "\n";
        return false;
    }
    for (std::string line; std::getline(file, line);) {
        std::istringstream in(line);
        task t;
        in >> t.name >> t.ready_at;
        for (int ticks; in >> ticks;) {
            t.parts.push_back(ticks);
        }
        if (t.parts.size() % 2 == 0) {
            std::cerr << "schedsim: a task ends with running: " << line << "\n";
            return false;
        }
        tasks.push_back(t);
    }
    return true;
}

int main(int argc, char **argv)
{
    std::vector<std::string> args(argv + 1, argv + argc);
    int number = args.size() == 3 ? std::atoi(args[1].c_str()) : 0;
    if (number < 1 || (args[0] != "rr" && args[0] != "feedback")) {
        std::cerr << "usage: schedsim rr <ticks> <file> | feedback <boost> <file>\n";
        return 2;
    }
    std::vector<task> tasks;
    if (!read_tasks(args[2], tasks)) {
        return 1;
    }
    std::unique_ptr<policy> p;
    if (args[0] == "rr") {
        p = std::make_unique<round_robin>(number);
    } else {
        p = std::make_unique<feedback>(number, tasks.size());
    }
    simulate(tasks, *p);
}
