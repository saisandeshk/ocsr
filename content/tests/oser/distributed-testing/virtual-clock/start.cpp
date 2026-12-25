#include <functional>
#include <string>
#include <vector>

enum class Kind { Message, Timer, Request };

/* Which of two events at the same time comes first: the one that was scheduled earlier or later. */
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
    explicit Simulator(unsigned seed, Ties ties = Ties::EarlierFirst)
    {
        (void)seed, (void)ties;
    }

    /* Virtual milliseconds. It begins at 0. */
    long long now() const
    {
        return -1;
    }

    /* A number from least to most, both included. */
    int random(int least, int most)
    {
        (void)most;
        return least - 1;
    }

    /* Schedules an event so many milliseconds from now. */
    void after(long long delay, Kind kind, int node, std::string what, std::function<void()> action)
    {
        (void)delay, (void)kind, (void)node, (void)what, (void)action;
    }

    /* Delivers the next event. False when there is none. */
    bool step()
    {
        return false;
    }

    /* Delivers everything up to this time, also what is due right then. */
    void run_until(long long time)
    {
        (void)time;
    }

    /* What was delivered so far, in order. */
    const std::vector<Delivery> &trace() const
    {
        return deliveries;
    }

private:
    std::vector<Delivery> deliveries;
};
