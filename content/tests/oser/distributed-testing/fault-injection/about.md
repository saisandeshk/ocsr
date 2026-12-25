The tests bring the programs of the nodes. You write the cluster that runs them, and everything that can go wrong in it:

```cpp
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
    using Boot =
        std::function<std::unique_ptr<Process>(Cluster &, int node)>;

    Cluster(int size, Boot boot);

    /* For the processes */
    void send(int from, int to, const std::string &text);
    void set_timer(int node, long long delay, const std::string &name);
    long long now() const;          /* monotonic, from 0, for all nodes */
    long long wall(int node) const; /* now and the offset of the node */
    Disk &disk(int node);

    /* For the experiment */
    void cut(int from, int to);
    void restore(int from, int to);
    void set_delay(int from, int to, long long ms); /* 1 to begin with */
    void set_twice(int from, int to, bool twice); /* all arrive twice */
    void pause(int node);
    void resume(int node);
    void crash(int node);
    void restart(int node);
    void set_offset(int node, long long ms); /* 0 to begin with */

    /* Runs everything up to this time, also what is due right then. */
    void run_until(long long time);
    const std::vector<Record> &trace() const;
};
```

- Every link has one direction. What is sent while it is cut is lost. What is already under way still arrives.
- A delay counts for the messages that are sent after it was set.
- Messages and timers of a paused node wait. They come in their order as soon as it goes on, at the time it is then.
- A crash ends the process and all its timers. Messages that arrive before the restart are lost. Those that arrive after it reach the new process.
- Sending, receiving and a timer each count as one event for the logical clock. The cluster does the counting, and a crash does not set it back.
- What happens at the same time happens in the order in which it was scheduled.

The two events that no wall clock can order, and why nobody may lower the quorum, are for you to find and to explain.
