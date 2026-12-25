#include <functional>
#include <map>
#include <memory>
#include <string>
#include <vector>

/* What runs on a node. */
class Process {
public:
    virtual ~Process() = default;
    virtual void receive(int from, const std::string &text) = 0;
    virtual void timer(const std::string &name) = 0;
};

/* What a node keeps over a crash. */
using Disk = std::map<std::string, std::string>;

struct Record {
    enum Kind { Send, Receive, Timer } kind;
    int node;
    int peer;         /* the other end, or the node itself for a Timer */
    std::string text; /* of the message, or the name of the timer */
    long long time;   /* monotonic */
    long long wall;   /* what the wall clock of the node shows */
    int logical;
};

class Cluster {
public:
    /* Makes the process of a node, at the start and at every restart. */
    using Boot = std::function<std::unique_ptr<Process>(Cluster &, int node)>;

    Cluster(int size, Boot boot) : disks(size)
    {
        (void)boot;
    }

    /* For the processes */

    void send(int from, int to, const std::string &text)
    {
        (void)from, (void)to, (void)text;
    }

    void set_timer(int node, long long delay, const std::string &name)
    {
        (void)node, (void)delay, (void)name;
    }

    /* Monotonic, from 0, the same for all nodes. */
    long long now() const
    {
        return -1;
    }

    long long wall(int node) const
    {
        (void)node;
        return -1;
    }

    Disk &disk(int node)
    {
        return disks[node];
    }

    /* For the experiment */

    void cut(int from, int to)
    {
        (void)from, (void)to;
    }

    void restore(int from, int to)
    {
        (void)from, (void)to;
    }

    /* 1 to begin with. */
    void set_delay(int from, int to, long long ms)
    {
        (void)from, (void)to, (void)ms;
    }

    /* Whether every message on this link arrives twice. */
    void set_twice(int from, int to, bool twice)
    {
        (void)from, (void)to, (void)twice;
    }

    void pause(int node)
    {
        (void)node;
    }

    void resume(int node)
    {
        (void)node;
    }

    void crash(int node)
    {
        (void)node;
    }

    void restart(int node)
    {
        (void)node;
    }

    /* How far the wall clock of a node is ahead. 0 to begin with. */
    void set_offset(int node, long long ms)
    {
        (void)node, (void)ms;
    }

    /* Runs everything up to this time, also what is due right then. */
    void run_until(long long time)
    {
        (void)time;
    }

    const std::vector<Record> &trace() const
    {
        return records;
    }

private:
    std::vector<Disk> disks;
    std::vector<Record> records;
};
