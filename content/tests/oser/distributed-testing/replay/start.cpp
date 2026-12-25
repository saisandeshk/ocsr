#include <functional>
#include <memory>
#include <optional>
#include <string>
#include <vector>

/* From the step before. */
struct Operation {
    int id;
    enum Kind { Put, Get } kind;
    std::string value;
    long long called;
    std::optional<long long> returned;
};
enum class Verdict { Linearizable, Violation, Inconclusive };
struct Decision {
    Verdict verdict;
    std::vector<int> order;
};
Decision linearize(const std::string &initial, const std::vector<Operation> &history);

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
    /* Nothing when no answer ever comes. Throws std::logic_error when this step cannot happen now. */
    virtual std::optional<Answer> carry_out(const Step &s) = 0;
};
using Make = std::function<std::unique_ptr<System>()>;

struct Report {
    Verdict verdict;
    std::optional<int> wrong;         /* the step with the earliest answer that no order explains */
    int unanswered;                   /* how many Put and Get */
    std::optional<long long> resumed; /* from the last Heal to the first answer after it */
};

/* The key holds `initial` when a system starts. */
Report replay(const std::string &initial, const std::vector<Step> &scenario, const Make &make)
{
    (void)initial, (void)scenario, (void)make;
    return {Verdict::Inconclusive, {}, -1, {}};
}

/* Takes out what the violation does not need. */
std::vector<Step> shrink(const std::string &initial, const std::vector<Step> &scenario,
                         const Make &make)
{
    (void)initial, (void)scenario, (void)make;
    return {};
}
