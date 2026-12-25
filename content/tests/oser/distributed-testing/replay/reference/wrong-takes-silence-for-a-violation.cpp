#include "history.h"

#include <algorithm>
#include <functional>
#include <memory>
#include <optional>
#include <stdexcept>
#include <string>
#include <vector>

struct Step {
    int id;
    long long time;
    enum Kind { Put, Get, Fault, Heal } kind;
    std::string value;
};

struct Answer {
    long long time;
    std::string value;
};

class System {
public:
    virtual ~System() = default;
    virtual std::optional<Answer> carry_out(const Step &s) = 0;
};
using Make = std::function<std::unique_ptr<System>()>;

struct Report {
    Verdict verdict;
    std::optional<int> wrong;
    int unanswered;
    std::optional<long long> resumed;
};

/* What was known of a history at this moment: later calls did not exist yet, and later answers had not come. */
static std::vector<Operation> until(long long time, const std::vector<Operation> &history)
{
    std::vector<Operation> known;
    for (Operation o : history) {
        if (o.called > time)
            continue;
        if (o.returned && *o.returned > time)
            o.returned.reset();
        known.push_back(o);
    }
    return known;
}

/* The operation with the earliest answer that cannot be explained. There is one, since the whole history cannot be. */
static int first_wrong(const std::string &initial, const std::vector<Operation> &history)
{
    std::vector<Operation> answered;
    for (const Operation &o : history)
        if (o.returned)
            answered.push_back(o);
    auto earlier = [](const Operation &a, const Operation &b) { return a.returned < b.returned; };
    std::sort(answered.begin(), answered.end(), earlier);
    auto wrong = std::find_if(answered.begin(), answered.end(), [&](const Operation &o) {
        return linearize(initial, until(*o.returned, history)).verdict == Verdict::Violation;
    });
    return wrong == answered.end() ? -1 : wrong->id;
}

Report replay(const std::string &initial, const std::vector<Step> &scenario, const Make &make)
{
    std::unique_ptr<System> system = make();
    std::vector<Operation> history;
    std::optional<long long> healed;
    Report report{};
    for (const Step &s : scenario) {
        std::optional<Answer> a = system->carry_out(s);
        if (s.kind == Step::Heal)
            healed = s.time;
        if (s.kind == Step::Fault || s.kind == Step::Heal)
            continue;
        bool put = s.kind == Step::Put;
        history.push_back({s.id, put ? Operation::Put : Operation::Get, put ? s.value : a ? a->value : "", s.time, {}});
        if (a)
            history.back().returned = a->time;
        else
            report.unanswered++;
    }

    report.verdict = linearize(initial, history).verdict;
    if (report.unanswered > 0)
        report.verdict = Verdict::Violation;
    if (report.verdict == Verdict::Violation)
        report.wrong = first_wrong(initial, history);
    for (const Operation &o : history)
        if (healed && o.returned && *o.returned > *healed)
            report.resumed = std::min(report.resumed.value_or(*o.returned - *healed), *o.returned - *healed);
    return report;
}

/* Which step is wrong, if any. A scenario that cannot happen shows nothing. */
static std::optional<int> wrong_in(const std::string &initial, const std::vector<Step> &scenario, const Make &make)
{
    try {
        return replay(initial, scenario, make).wrong;
    } catch (const std::logic_error &) {
        return {};
    }
}

std::vector<Step> shrink(const std::string &initial, const std::vector<Step> &scenario, const Make &make)
{
    std::vector<Step> left = scenario;
    const std::optional<int> wrong = wrong_in(initial, left, make);
    if (!wrong)
        return left;
    /* Once a step is gone, others may not be needed any more either. So it goes around until nothing changes. */
    for (bool smaller = true; smaller;) {
        smaller = false;
        for (std::size_t i = 0; i < left.size();) {
            std::vector<Step> without = left;
            without.erase(without.begin() + static_cast<std::ptrdiff_t>(i));
            if (wrong_in(initial, without, make) == wrong) {
                left = std::move(without);
                smaller = true;
            } else {
                i++;
            }
        }
    }
    return left;
}
