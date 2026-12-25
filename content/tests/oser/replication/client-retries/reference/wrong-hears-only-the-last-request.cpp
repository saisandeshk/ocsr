#include <algorithm>
#include <cstdio>
#include <functional>
#include <map>
#include <optional>
#include <random>
#include <set>
#include <tuple>
#include <vector>

/* From one moment on, and before another. */
struct Span {
    int from = 0, until = 0;
    bool contains(int time) const { return from <= time && time < until; }
};

/* What the relay does with the messages of one direction. They are numbered
   as they are sent, from 1 on. */
struct Way {
    int takes = 10;               /* so long a message is on its way */
    std::map<int, int> late = {}; /* these take so long instead */
    std::set<int> lost = {};      /* these never arrive */
    Span cut = {};                /* what is sent now never arrives */
    Span held = {};               /* what is sent now leaves at its end */
};

/* When the client tries again. */
struct Policy {
    int timeout = 100;   /* so long it waits after each request */
    int attempts = 5;    /* requests for one operation at most */
    int budget = 100000; /* so long one operation may take in all */
    int pause = 0;       /* between the first timeout and the second request,
                            and twice as long after each further timeout */
    int longest = 10000; /* but no pause is longer than this */
    int jitter = 0;      /* 0 to so much is added to each pause, at random */
    unsigned seed = 1;
};

/* One operation, as the client sees it. */
struct Operation {
    std::vector<int> sent;     /* when each of its requests left */
    std::optional<int> answer; /* nothing when the outcome is unknown */
    int over = 0;              /* when the answer came or it gave up */
};

struct Report {
    std::vector<Operation> client;
    /* What the service has seen once nothing is on its way any more. */
    int arrived = 0;            /* requests */
    std::vector<int> committed; /* operations, in the order it did them */
    int value = 0;
};

/* What happens next, and when. In the same millisecond messages come before timers, else the older one first. */
class Clock {
public:
    int now() const { return time; }
    void message(int at, std::function<void()> action) { events[{at, 0, count++}] = std::move(action); }
    void timer(int delay, std::function<void()> action) { events[{time + delay, 1, count++}] = std::move(action); }

    void run()
    {
        while (!events.empty()) {
            auto next = events.extract(events.begin());
            time = std::get<0>(next.key());
            next.mapped()();
        }
    }

private:
    std::map<std::tuple<int, int, int>, std::function<void()>> events;
    int time = 0, count = 0;
};

class Relay {
public:
    Relay(Clock &c, const Way &w) : clock(c), way(w) {}

    /* `arrive` is called at the other end, if the message gets there. */
    void send(std::function<void()> arrive)
    {
        int number = ++count, leaves = clock.now();
        if (way.lost.contains(number) || way.cut.contains(leaves))
            return;
        if (way.held.contains(leaves))
            leaves = way.held.until;
        auto late = way.late.find(number);
        clock.message(leaves + (late == way.late.end() ? way.takes : late->second), std::move(arrive));
    }

private:
    Clock &clock;
    const Way &way;
    int count = 0;
};

class Service {
public:
    explicit Service(Report &r) : report(r) {}

    int receive(int operation, int amount)
    {
        report.arrived++;
        auto known = answers.find(operation);
        if (known != answers.end())
            return known->second;
        report.committed.push_back(operation);
        return answers[operation] = report.value += amount;
    }

private:
    Report &report;
    std::map<int, int> answers;
};

class Client {
public:
    Client(Clock &c, const Policy &p, std::vector<Operation> &o) : clock(c), policy(p), operations(o), dice(p.seed) {}

    std::function<void(int operation)> send;
    std::function<void()> ready; /* for the next operation */

    void begin()
    {
        operations.emplace_back();
        pause = std::min(policy.pause, policy.longest);
        open = true;
        in(policy.budget, [this] { finish({}); });
        request();
    }

    void receive(int operation, int answer)
    {
        if (open && operation == current())
            finish(answer);
    }

private:
    int current() const { return static_cast<int>(operations.size()); }

    /* Only if the operation is still open then. */
    void in(int delay, std::function<void()> action)
    {
        clock.timer(delay, [this, operation = current(), action = std::move(action)] {
            if (open && operation == current())
                action();
        });
    }

    void request()
    {
        operations.back().sent.push_back(clock.now());
        send(current());
        in(policy.timeout, [this] { try_again(); });
    }

    void try_again()
    {
        if (static_cast<int>(operations.back().sent.size()) == policy.attempts)
            return finish({});
        in(pause + std::uniform_int_distribution(0, policy.jitter)(dice), [this] { request(); });
        pause = std::min(2 * pause, policy.longest);
    }

    void finish(std::optional<int> answer)
    {
        operations.back().answer = answer;
        operations.back().over = clock.now();
        open = false;
        ready();
    }

    Clock &clock;
    const Policy &policy;
    std::vector<Operation> &operations;
    std::mt19937 dice;
    int pause = 0;
    bool open = false;
};

Report simulate(const std::vector<int> &amounts, const Way &there, const Way &back, const Policy &policy)
{
    Report report;
    Clock clock;
    Relay requests(clock, there), replies(clock, back);
    Service service(report);
    Client client(clock, policy, report.client);

    client.send = [&](int operation) {
        requests.send([&, operation, attempt = report.client.back().sent.size()] {
            int answer = service.receive(operation, amounts[operation - 1]);
            replies.send([&, operation, answer, attempt] {
                if (attempt == report.client.back().sent.size())
                    client.receive(operation, answer);
            });
        });
    };
    client.ready = [&] {
        if (report.client.size() < amounts.size())
            client.begin();
    };
    client.ready();
    clock.run();
    return report;
}

int main()
{
    /* The first reply comes only after the timeout. */
    Way back;
    back.late[1] = 250;
    Report r = simulate({3}, Way{}, back, Policy{});
    for (const Operation &o : r.client)
        std::printf("%zu requests, %s after %d ms\n", o.sent.size(),
                    o.answer ? "answered" : "unknown", o.over);
    std::printf("%d arrived, %zu committed\n", r.arrived, r.committed.size());
}
