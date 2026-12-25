The tests bring the store with one key, right ones and wrong ones. You write what runs a recorded scenario against it, judges the answers and makes the scenario smaller:

```cpp
struct Step {
    int id; /* stays the same when other steps are taken out */
    long long time;
    enum Kind { Put, Get, Fault, Heal } kind;
    std::string value; /* of a Put, or which fault this is */
};

struct Answer {
    long long time;    /* when it came */
    std::string value; /* only of a Get */
};

/* A system that has just started. */
class System {
public:
    virtual ~System() = default;
    /* Nothing when no answer ever comes. Always nothing for a Fault and a
       Heal. Throws std::logic_error when this step cannot happen now. */
    virtual std::optional<Answer> carry_out(const Step &s) = 0;
};
using Make = std::function<std::unique_ptr<System>()>;

struct Report {
    Verdict verdict;                  /* of linearize */
    std::optional<int> wrong;         /* only of a Violation */
    int unanswered;                   /* how many Put and Get */
    std::optional<long long> resumed; /* milliseconds */
};

/* The key holds `initial` when a system starts. */
Report replay(const std::string &initial,
              const std::vector<Step> &scenario, const Make &make);

std::vector<Step> shrink(const std::string &initial,
                         const std::vector<Step> &scenario,
                         const Make &make);
```

- The steps are in the order of their times, and each is carried out once. An answer can come after later steps have begun. No two times are the same.
- `wrong` is the step with the earliest answer that no order explains, whatever comes after it.
- `resumed` is the time from the last `Heal` to the first answer after it. It is empty when there is no such answer, or no `Heal`.
- `replay` lets the `std::logic_error` of a system through.
- `shrink` takes steps out as long as the same step stays wrong. In what it returns, no single step can be taken out any more: either another step or none would be wrong then, or the rest would be impossible. When there is no violation, it returns the whole scenario.

`Operation`, `Verdict` and `linearize` are those of the step before. A file `linearizability.cpp` in the same folder becomes part of the program by itself.

Runs against your own Raft and your own sharded store, with their terms, placements and log indexes, are yours to look at. So is the file in which you keep a seed and its scenario.
