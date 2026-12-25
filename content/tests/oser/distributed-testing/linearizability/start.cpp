#include <optional>
#include <string>
#include <vector>

struct Operation {
    int id;
    enum Kind { Put, Get } kind;
    std::string value; /* what was written, or what was read */
    long long called;
    std::optional<long long> returned; /* nothing without an answer */
};

enum class Verdict { Linearizable, Violation, Inconclusive };

struct Decision {
    Verdict verdict;
    std::vector<int> order; /* the ids, when it is linearizable */
};

/* The key holds `initial` before the first operation. */
Decision linearize(const std::string &initial, const std::vector<Operation> &history)
{
    (void)initial, (void)history;
    return {Verdict::Inconclusive, {-1}};
}
