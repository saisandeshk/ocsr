#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <algorithm>
#include <map>
#include <memory>
#include <optional>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>

namespace tests {

using Scenario = std::vector<Step>;

static Step put(int id, long long time, std::string value) { return {id, time, Step::Put, value}; }
static Step get(int id, long long time) { return {id, time, Step::Get, ""}; }
static Step fault(int id, long long time, std::string what) { return {id, time, Step::Fault, what}; }
static Step heal(int id, long long time, std::string what) { return {id, time, Step::Heal, what}; }

static std::string ids(const Scenario &steps)
{
    std::string all;
    for (const Step &s : steps)
        all += (all.empty() ? "" : " ") + std::to_string(s.id);
    return all;
}

/* ---- Systems whose answers are given ---- */

/* What a Get reads and when, by the ids of the steps. A step that is not here gets no answer. */
using Answers = std::map<int, Answer>;
class Scripted : public System {
public:
    Scripted(Answers answers, std::vector<int> *seen) : answers(std::move(answers)), seen(seen) {}
    std::optional<Answer> carry_out(const Step &s) override
    {
        if (seen)
            seen->push_back(s.id);
        auto a = answers.find(s.id);
        return a == answers.end() ? std::nullopt : std::optional(a->second);
    }

private:
    Answers answers;
    std::vector<int> *seen;
};
static Make scripted(Answers answers, std::vector<int> *seen = nullptr)
{
    return [=] { return std::make_unique<Scripted>(answers, seen); };
}
/* "yes", "no: 7" or "inconclusive", and the number of operations without an answer when there are any. */
static std::string judged(const Scenario &scenario, const Make &make)
{
    Report r = replay("0", scenario, make);
    std::string all = r.verdict == Verdict::Linearizable ? "yes" : r.verdict == Verdict::Violation ? "no" : "inconclusive";
    if (r.wrong)
        all += ": " + std::to_string(*r.wrong);
    if (r.unanswered)
        all += ", " + std::to_string(r.unanswered) + " unanswered";
    return all;
}
static std::string resumed(const Scenario &scenario, const Make &make)
{
    Report r = replay("0", scenario, make);
    return r.resumed ? std::to_string(*r.resumed) + " ms" : "not";
}

TEST(right_answers)
{
    CHECK_EQ(judged({get(1, 10), put(2, 20, "a"), get(3, 30)}, scripted({{1, {15, "0"}}, {2, {25, ""}}, {3, {35, "a"}}})), "yes");
}
TEST(a_stale_read)
{
    CHECK_EQ(judged({put(1, 10, "a"), get(2, 20)}, scripted({{1, {15, ""}}, {2, {25, "0"}}})), "no: 2");
}
TEST(an_answer_can_come_after_later_steps)
{
    CHECK_EQ(judged({put(1, 10, "a"), get(2, 20), get(3, 40)}, scripted({{1, {55, ""}}, {2, {25, "0"}}, {3, {45, "a"}}})), "yes");
    CHECK_EQ(judged({put(1, 10, "a"), get(2, 20), get(3, 40)}, scripted({{1, {55, ""}}, {2, {25, "a"}}, {3, {45, "0"}}})), "no: 3");
}
TEST(the_first_of_several_wrong_answers_counts)
{
    CHECK_EQ(judged({put(5, 10, "a"), get(9, 20), get(7, 30), get(8, 40)}, scripted({{5, {15, ""}}, {9, {25, "a"}}, {7, {35, "0"}}, {8, {45, "x"}}})), "no: 7");
}
TEST(first_is_the_answer_and_not_the_call)
{
    CHECK_EQ(judged({put(1, 10, "a"), get(2, 20), get(3, 30)}, scripted({{1, {15, ""}}, {2, {95, "0"}}, {3, {35, "0"}}})), "no: 3");
}
TEST(a_write_can_wait_until_its_answer)
{
    /* The write of b has its answer at 60. Up to then a read may see what was there before. */
    CHECK_EQ(judged({put(1, 10, "a"), put(2, 20, "b"), get(3, 40)}, scripted({{1, {15, ""}}, {2, {60, ""}}, {3, {50, "a"}}})), "yes");
    CHECK_EQ(judged({put(1, 10, "a"), put(2, 20, "b"), get(3, 70)}, scripted({{1, {15, ""}}, {2, {60, ""}}, {3, {75, "a"}}})), "no: 3");
    CHECK_EQ(judged({put(1, 10, "a"), put(2, 20, "b"), get(3, 25), get(4, 40), get(5, 50)},
                    scripted({{1, {80, ""}}, {2, {90, ""}}, {3, {30, "a"}}, {4, {45, "b"}}, {5, {55, "a"}}})), "no: 5");
}
TEST(no_answer_is_no_violation)
{
    CHECK_EQ(judged({put(1, 10, "a"), get(2, 20), get(3, 30)}, scripted({{3, {35, "a"}}})), "yes, 2 unanswered");
    CHECK_EQ(judged({put(1, 10, "a"), get(2, 20), get(3, 30)}, scripted({{3, {35, "0"}}})), "yes, 2 unanswered");
    CHECK_EQ(judged({put(1, 10, "a"), get(2, 20)}, scripted({{2, {25, "b"}}})), "no: 2, 1 unanswered");
}
TEST(faults_are_carried_out_but_are_no_operations)
{
    std::vector<int> seen;
    Scenario s = {put(4, 10, "a"), fault(1, 20, "cut"), get(3, 30), heal(2, 40, "cut"), get(5, 50)};
    CHECK_EQ(judged(s, scripted({{4, {15, ""}}, {5, {55, "a"}}}, &seen)), "yes, 1 unanswered");
    CHECK_EQ(seen, (std::vector<int>{4, 1, 3, 2, 5}));
}
TEST(more_operations_than_the_checker_takes)
{
    Scenario s = {fault(100, 1, "cut"), heal(101, 2, "cut")};
    Answers a;
    for (int i = 1; i <= 8; i++) {
        s.push_back(get(i, 10 * i));
        a[i] = {10 * i + 5, "0"};
    }
    CHECK_EQ(judged(s, scripted(a)), "yes");
    s.push_back(get(9, 90));
    a[9] = {95, "x"};
    CHECK_EQ(judged(s, scripted(a)), "inconclusive");
}
TEST(service_resumes_with_the_first_answer_after_the_heal)
{
    Scenario s = {put(1, 10, "a"), fault(2, 20, "cut"), get(3, 30), heal(4, 100, "cut"), get(5, 110), get(6, 150)};
    CHECK_EQ(resumed(s, scripted({{1, {15, ""}}, {6, {157, "a"}}})), "57 ms");
    CHECK_EQ(resumed(s, scripted({{1, {15, ""}}, {5, {190, "a"}}, {6, {157, "a"}}})), "57 ms");
    CHECK_EQ(resumed(s, scripted({{1, {15, ""}}, {3, {103, "a"}}, {6, {157, "a"}}})), "3 ms");
}
TEST(the_last_heal_counts)
{
    Scenario s = {fault(1, 10, "a"), fault(2, 20, "b"), heal(3, 30, "a"), get(4, 40), heal(5, 50, "b"), get(6, 60)};
    CHECK_EQ(resumed(s, scripted({{4, {45, "0"}}, {6, {68, "0"}}})), "18 ms");
}
TEST(without_a_heal_or_an_answer_nothing_resumes)
{
    CHECK_EQ(resumed({get(1, 10), heal(2, 20, "cut"), get(3, 30)}, scripted({{1, {15, "0"}}, {3, {35, "0"}}})), "15 ms");
    CHECK_EQ(resumed({get(1, 10), heal(2, 20, "cut"), get(3, 30)}, scripted({{1, {15, "0"}}})), "not");
    CHECK_EQ(resumed({get(1, 10), fault(2, 20, "cut"), get(3, 30)}, scripted({{1, {15, "0"}}, {3, {35, "0"}}})), "not");
}

/* ---- A store with a copy ---- */

/* While they are cut off from each other, the copy does not get what is written. A stale store reads from it nevertheless. When the
   store is frozen or down, there is no answer. One that forgets has only the first value after it was down. */
class Store : public System {
public:
    Store(bool stale, bool forgets) : stale(stale), forgets(forgets) {}
    std::optional<Answer> carry_out(const Step &s) override
    {
        if (s.kind == Step::Fault) {
            if (!faults.insert(s.value).second)
                throw std::logic_error("this fault is there already");
            return {};
        }
        if (s.kind == Step::Heal) {
            bool was = faults.erase(s.value) > 0;
            if (!was && s.value != "down")
                throw std::logic_error("there is no such fault");
            if (s.value == "cut")
                copy = value;
            if (s.value == "down" && was && forgets)
                value = copy = "0";
            return {};
        }
        if (faults.count("frozen") || faults.count("down"))
            return {};
        if (s.kind == Step::Get)
            return Answer{s.time + 5, stale && faults.count("cut") ? copy : value};
        value = s.value;
        if (!faults.count("cut"))
            copy = value;
        return Answer{s.time + 5, ""};
    }

private:
    bool stale, forgets;
    std::string value = "0", copy = "0";
    std::set<std::string> faults;
};
static std::unique_ptr<System> right() { return std::make_unique<Store>(false, false); }
static std::unique_ptr<System> stale() { return std::make_unique<Store>(true, false); }
static std::unique_ptr<System> stale_and_forgetful() { return std::make_unique<Store>(true, true); }

static const Scenario LONG = {put(1, 10, "a"), get(2, 20), fault(3, 30, "cut"), put(4, 40, "b"), get(5, 50), heal(6, 60, "cut"), get(7, 70)};

TEST(a_store_that_reads_its_copy_and_one_that_does_not)
{
    CHECK_EQ(judged(LONG, stale), "no: 5");
    CHECK_EQ(judged(LONG, right), "yes");
    CHECK_EQ(resumed(LONG, right), "15 ms");
}
TEST(every_replay_begins_with_a_new_system)
{
    CHECK_EQ(judged(LONG, stale), "no: 5");
    CHECK_EQ(judged({get(1, 10)}, stale), "yes");
    CHECK_EQ(judged(LONG, stale), "no: 5");
}
TEST(an_impossible_scenario_is_not_judged)
{
    CHECK_EQ(judged({fault(1, 10, "cut"), heal(2, 20, "cut")}, right), "yes");
    bool thrown = false;
    try {
        replay("0", {get(1, 10), heal(2, 20, "cut")}, right);
    } catch (const std::logic_error &) {
        thrown = true;
    }
    CHECK(thrown);
}

static std::optional<int> wrong_in(const Scenario &s, const Make &make)
{
    try {
        return replay("0", s, make).wrong;
    } catch (const std::logic_error &) {
        return {};
    }
}
/* The ids of what your function leaves, or what is wrong with it. */
static std::string shrunk(const Scenario &scenario, const Make &make)
{
    Scenario left = shrink("0", scenario, make);
    std::string all = ids(left);
    std::size_t next = 0;
    for (const Step &s : scenario)
        if (next < left.size() && left[next].id == s.id && left[next].time == s.time && left[next].kind == s.kind && left[next].value == s.value)
            next++;
    if (next != left.size())
        return all + ", which is no part of the scenario";
    std::optional<int> wrong = wrong_in(scenario, make);
    if (wrong_in(left, make) != wrong)
        return all + ", where step " + std::to_string(wrong.value_or(-1)) + " is not the wrong one";
    for (std::size_t i = 0; wrong && i < left.size(); i++) {
        Scenario less = left;
        less.erase(less.begin() + static_cast<long>(i));
        if (wrong_in(less, make) == wrong)
            return all + ", but " + std::to_string(left[i].id) + " is not needed";
    }
    return all;
}

TEST(only_what_the_violation_needs_is_left)
{
    CHECK_EQ(shrunk(LONG, stale), "3 4 5");
}
TEST(without_a_violation_everything_stays)
{
    CHECK_EQ(shrunk(LONG, right), "1 2 3 4 5 6 7");
}
TEST(a_heal_has_to_go_before_its_fault)
{
    Scenario s = {fault(1, 10, "slow"), heal(2, 20, "slow"), fault(3, 30, "slow"), fault(4, 40, "cut"), put(5, 50, "a"), get(6, 60), heal(7, 70, "slow")};
    CHECK_EQ(shrunk(s, stale), "4 5 6");
}
TEST(another_fault_has_to_go_before_its_heal)
{
    /* Without step 4 nothing is answered any more. Once step 3 is gone, nobody needs it. */
    CHECK_EQ(shrunk({fault(1, 10, "cut"), put(2, 20, "a"), fault(3, 30, "down"), heal(4, 40, "down"), get(5, 50)}, stale), "1 2 5");
}
TEST(the_same_step_stays_wrong)
{
    Scenario s = {put(1, 10, "a"), fault(2, 20, "cut"), put(3, 30, "b"), get(4, 40), heal(5, 50, "cut"), fault(6, 60, "down"), heal(7, 70, "down"), get(8, 80)};
    CHECK_EQ(judged(s, stale_and_forgetful), "no: 4");
    CHECK_EQ(shrunk(s, stale_and_forgetful), "2 3 4");
}
TEST(two_steps_that_only_go_together_may_stay)
{
    std::string left = shrunk({fault(1, 10, "cut"), put(2, 20, "a"), fault(3, 30, "frozen"), heal(4, 40, "frozen"), get(5, 50), get(6, 60)}, stale);
    CHECK(left == "1 2 3 4 5" || left == "1 2 5");
}
TEST(of_two_reasons_one_is_left)
{
    std::string left = shrunk({fault(1, 10, "cut"), put(2, 20, "a"), put(3, 30, "b"), get(4, 40)}, stale);
    CHECK(left == "1 2 4" || left == "1 3 4");
}

} // namespace tests
