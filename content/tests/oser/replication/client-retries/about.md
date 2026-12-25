The tests call one function. It plays a client, a relay and a service through in memory, with a clock that only counts milliseconds from 0 on and never waits.

```cpp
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
                const Way &back, const Policy &policy);
```

- The service is a counter that begins with 0. Operation 1 adds `amounts[0]`, operation 2 adds `amounts[1]`, and so on. The answer is the value after it.
- Every request carries the number of its operation. The service does each operation once, at the moment its request arrives, and answers every further request for it like the first.
- The client begins the next operation as soon as one is over.
- Any answer to the current operation will do, also a late one to an earlier request, and also one that comes during a pause.
- The client gives up when the wait after its last attempt has passed, or when the budget is used up. The service may still do the operation later.
- An answer in the same millisecond in which a wait or a pause ends still counts. Messages that arrive in the same millisecond arrive in the order in which they were sent.

What a timeout alone tells you is for you to put into words. So is the comparison of the policies, though the tests count the requests of both.
