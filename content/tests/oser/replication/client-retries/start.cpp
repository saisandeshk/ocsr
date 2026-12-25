#include <cstdio>
#include <map>
#include <optional>
#include <set>
#include <vector>

/* From one moment on, and before another. */
struct Span {
    int from = 0, until = 0;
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

Report simulate(const std::vector<int> &amounts, const Way &there,
                const Way &back, const Policy &policy)
{
    (void)amounts, (void)there, (void)back, (void)policy;
    return {};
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
