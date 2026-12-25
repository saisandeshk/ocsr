#include <algorithm>
#include <iostream>
#include <string>
#include <vector>

struct task {
    std::string name;
    int priority, arrival;
    int before, held, after; // ticks it still has to run without, with, and again without the lock
    bool waits = false;

    bool finished() const
    {
        return before + held + after == 0;
    }
};

class simulation {
public:
    simulation(std::vector<task> all, bool inherit) : tasks(std::move(all)), inherit(inherit) {}

    void run()
    {
        while (std::ranges::any_of(tasks, [](const task &t) { return !t.finished(); })) {
            task *t = choose();
            line += (line.empty() ? "" : " ") + (t ? t->name : "-");
            if (t) {
                int &left = t->before > 0 ? t->before : t->held > 0 ? t->held : t->after;
                left--;
            }
            tick++;
            if (owner && owner->held == 0) {
                unlock();
            }
        }
        std::cout << line << "\n";
    }

private:
    std::vector<task> tasks;
    bool inherit;
    task *owner = nullptr;
    std::vector<int> boosted;
    int tick = 0;
    std::string line;

    int effective(const task &t) const
    {
        std::size_t i = &t - tasks.data();
        return i < boosted.size() ? std::max(t.priority, boosted[i]) : t.priority;
    }

    void say(const task &who, const char *what) const
    {
        std::cout << tick << " " << who.name << " " << what;
        for (const task &t : tasks) {
            std::cout << " " << t.name << "=" << t.priority << "/" << effective(t);
        }
        std::cout << "\n";
    }

    // Who runs at this tick. Whoever needs the lock takes it here, or waits and lets the next one be chosen.
    task *choose()
    {
        for (;;) {
            task *best = nullptr;
            for (task &t : tasks) {
                bool ready = t.arrival <= tick && !t.finished() && !t.waits;
                if (ready && (!best || effective(t) > effective(*best))) {
                    best = &t;
                }
            }
            if (!best || best == owner || best->before > 0 || best->held == 0) {
                return best;
            }
            if (!owner) {
                owner = best;
                say(*best, "locks");
                return best;
            }
            best->waits = true;
            if (inherit) {
                boosted.resize(tasks.size());
                int &b = boosted[owner - tasks.data()];
                b = std::max(b, best->priority);
            }
            say(*best, "waits");
        }
    }

    void unlock()
    {
        task &old = *owner;
        owner = nullptr;
        say(old, "unlocks");
        for (task &t : tasks) {
            if (t.waits && (!owner || t.priority > owner->priority)) {
                owner = &t;
            }
        }
        if (owner) {
            owner->waits = false;
            say(*owner, "wakes");
        }
    }
};

int main(int argc, char **argv)
{
    std::string mode = argc == 2 ? argv[1] : "";
    if (mode != "none" && mode != "inherit") {
        std::cerr << "usage: inversion none|inherit\n";
        return 2;
    }
    std::vector<task> tasks;
    task t;
    while (std::cin >> t.name >> t.priority >> t.arrival >> t.before >> t.held >> t.after) {
        tasks.push_back(t);
    }
    simulation(std::move(tasks), mode == "inherit").run();
}
