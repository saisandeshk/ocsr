#include "simulator.h"

#include <algorithm>
#include <functional>
#include <map>
#include <memory>
#include <string>
#include <utility>
#include <vector>

class Process {
public:
    virtual ~Process() = default;
    virtual void receive(int from, const std::string &text) = 0;
    virtual void timer(const std::string &name) = 0;
};

using Disk = std::map<std::string, std::string>;

struct Record {
    enum Kind { Send, Receive, Timer } kind;
    int node;
    int peer;
    std::string text;
    long long time;
    long long wall;
    int logical;
};

class Cluster {
public:
    using Boot = std::function<std::unique_ptr<Process>(Cluster &, int node)>;

    Cluster(int size, Boot boot) : boot(std::move(boot)), nodes(size)
    {
        for (Node &n : nodes)
            n.links.resize(size);
        for (int i = 0; i < size; i++)
            restart(i);
    }

    /* ---- For the processes ---- */

    void send(int from, int to, const std::string &text)
    {
        int logical = ++nodes[from].logical;
        record(Record::Send, from, to, text);
        const Link link = nodes[from].links[to];
        if (link.cut)
            return;
        for (int copy = 0; copy < (link.twice ? 2 : 1); copy++)
            events.after(link.delay, Kind::Message, to, text, [=, this] {
                reach(to, [=, this] {
                    nodes[to].logical = std::max(nodes[to].logical, logical) + 1;
                    record(Record::Receive, to, from, text);
                    nodes[to].process->receive(from, text);
                });
            });
    }

    /* Counts in monotonic time, so that nobody can move a deadline by setting a clock. */
    void set_timer(int node, long long delay, const std::string &name)
    {
        events.after(delay, Kind::Timer, node, name, [=, this, life = nodes[node].life] {
            reach(node, [=, this] {
                if (nodes[node].life != life)
                    return; /* the process that has set it is gone */
                nodes[node].logical++;
                record(Record::Timer, node, node, name);
                nodes[node].process->timer(name);
            });
        });
    }

    long long now() const
    {
        return events.now();
    }

    long long wall(int node) const
    {
        return now() + nodes[node].offset;
    }

    Disk &disk(int node)
    {
        return nodes[node].disk;
    }

    /* ---- For the experiment ---- */

    void cut(int from, int to)
    {
        nodes[from].links[to].cut = true;
    }

    void restore(int from, int to)
    {
        nodes[from].links[to].cut = false;
    }

    void set_delay(int from, int to, long long ms)
    {
        nodes[from].links[to].delay = ms;
    }

    void set_twice(int from, int to, bool twice)
    {
        nodes[from].links[to].twice = twice;
    }

    void pause(int node)
    {
        nodes[node].paused = true;
    }

    void resume(int node)
    {
        nodes[node].paused = false;
        for (auto &what : std::exchange(nodes[node].waiting, {}))
            events.after(0, Kind::Message, node, "after the pause", [=, this] { reach(node, what); });
    }

    void crash(int node)
    {
        Node &n = nodes[node];
        n.down = true;
        n.life++;
        n.paused = false;
        n.waiting.clear();
    }

    void restart(int node)
    {
        nodes[node].down = false;
        if (!nodes[node].process)
            nodes[node].process = boot(*this, node);
    }

    void set_offset(int node, long long ms)
    {
        nodes[node].offset = ms;
    }

    void run_until(long long time)
    {
        events.run_until(time);
    }

    const std::vector<Record> &trace() const
    {
        return records;
    }

private:
    struct Link {
        bool cut = false, twice = false;
        long long delay = 1;
    };

    struct Node {
        std::vector<Link> links; /* to every other node */
        Disk disk;
        long long offset = 0;
        int logical = 0;

        std::unique_ptr<Process> process; /* none after a crash */
        int life = 0;                     /* how many processes there were before */
        bool paused = false, down = false;
        std::vector<std::function<void()>> waiting; /* for the end of the pause */
    };

    /* Something arrives at a node: now, after its pause, or never when it is down. */
    void reach(int node, std::function<void()> what)
    {
        if (nodes[node].paused)
            nodes[node].waiting.push_back(std::move(what));
        else if (!nodes[node].down)
            what();
    }

    void record(Record::Kind kind, int node, int peer, const std::string &text)
    {
        records.push_back({kind, node, peer, text, now(), wall(node), nodes[node].logical});
    }

    Boot boot;
    Simulator events{0};
    std::vector<Node> nodes;
    std::vector<Record> records;
};
