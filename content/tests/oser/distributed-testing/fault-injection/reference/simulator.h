/* The event queue of the first step. */
#pragma once
#include <functional>
#include <queue>
#include <random>
#include <string>
#include <utility>
#include <vector>

enum class Kind { Message, Timer, Request };
enum class Ties { EarlierFirst, LaterFirst };

struct Delivery {
    long long time;
    int sequence;
    Kind kind;
    int node;
    std::string what;
};

class Simulator {
public:
    explicit Simulator(unsigned seed, Ties ties = Ties::EarlierFirst) : numbers(seed), events(After{ties})
    {
    }

    long long now() const
    {
        return time;
    }

    int random(int least, int most)
    {
        /* std::uniform_int_distribution may give other numbers with another library. This does not. */
        return least + static_cast<int>(numbers() % static_cast<unsigned>(most - least + 1));
    }

    void after(long long delay, Kind kind, int node, std::string what, std::function<void()> action)
    {
        events.push({{time + delay, scheduled++, kind, node, std::move(what)}, std::move(action)});
    }

    bool step()
    {
        if (events.empty())
            return false;
        Event next = events.top(); /* a copy: the action may schedule more, and then the queue moves its events */
        events.pop();
        time = next.delivery.time;
        deliveries.push_back(next.delivery);
        next.action();
        return true;
    }

    void run_until(long long end)
    {
        while (!events.empty() && events.top().delivery.time <= end)
            step();
        time = end;
    }

    const std::vector<Delivery> &trace() const
    {
        return deliveries;
    }

private:
    struct Event {
        Delivery delivery;
        std::function<void()> action;
    };

    /* Whether a comes after b. No two events are equal, so there is only one order. */
    struct After {
        Ties ties;
        bool operator()(const Event &a, const Event &b) const
        {
            if (a.delivery.time != b.delivery.time)
                return a.delivery.time > b.delivery.time;
            return (a.delivery.sequence > b.delivery.sequence) == (ties == Ties::EarlierFirst);
        }
    };

    std::mt19937 numbers;
    std::priority_queue<Event, std::vector<Event>, After> events;
    std::vector<Delivery> deliveries;
    long long time = 0;
    int scheduled = 0;
};
