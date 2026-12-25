The tests put events of three small nodes into this class and look at the order in which they come out:

```cpp
enum class Kind { Message, Timer, Request };

/* Of two events at the same time, which one comes first: the one that
   was scheduled earlier or the one that was scheduled later. */
enum class Ties { EarlierFirst, LaterFirst };

struct Delivery {
    long long time;
    int sequence; /* 0 for the event that was scheduled first */
    Kind kind;
    int node;
    std::string what;
};

class Simulator {
public:
    explicit Simulator(unsigned seed, Ties ties = Ties::EarlierFirst);

    /* Virtual milliseconds. It begins at 0. */
    long long now() const;

    /* A number from least to most, both included. Follows from the
       seed and from how many were drawn before. */
    int random(int least, int most);

    /* Schedules an event so many milliseconds from now. Its action runs
       when it is delivered, and may schedule more. */
    void after(long long delay, Kind kind, int node, std::string what,
               std::function<void()> action);

    /* Delivers the next event. False when there is none. */
    bool step();

    /* Delivers everything up to this time, also what is due right then.
       Afterwards it is this time. */
    void run_until(long long time);

    /* What was delivered so far, in order. */
    const std::vector<Delivery> &trace() const;
};
```

- While an action runs, `now` is the time of its event.
- A delay can be 0, but not negative.

How you write the seed, the configuration and the trace into a file is up to you.
