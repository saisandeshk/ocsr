#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"
#include <poll.h>
#include <string>
#include <vector>

namespace tests { /* so that no name here gets in the way of yours */

using namespace std::chrono_literals;
using Clock = std::chrono::steady_clock;

/* The ids in one line: "A B". */
static std::string due(Deadlines &d, Tick now) { std::string s; for (const std::string &id : d.due(now)) s += (s.empty() ? "" : " ") + id; return s; }
static std::string next(Deadlines &d) { std::optional<Tick> tick = d.next(); return tick ? std::to_string(*tick) : "nothing"; }

TEST(without_deadlines_nothing_is_due)
{
    Deadlines d; CHECK_EQ(due(d, 100), ""); CHECK_EQ(next(d), "nothing");
}
TEST(a_deadline_is_due_at_its_tick_and_not_before)
{
    Deadlines d; d.set("A", 5); CHECK_EQ(next(d), "5");
    CHECK_EQ(due(d, 4), ""); CHECK_EQ(due(d, 5), "A");
}
TEST(it_is_reported_once)
{
    Deadlines d; d.set("A", 5); CHECK_EQ(due(d, 6), "A"); CHECK_EQ(due(d, 6), ""); CHECK_EQ(due(d, 100), ""); CHECK_EQ(next(d), "nothing");
}
TEST(a_moves_from_5_to_9_so_b_comes_first)
{
    Deadlines d; d.set("A", 5); d.set("B", 7); d.set("A", 9);
    CHECK_EQ(next(d), "7"); CHECK_EQ(due(d, 6), ""); CHECK_EQ(due(d, 7), "B");
    CHECK_EQ(next(d), "9"); CHECK_EQ(due(d, 8), ""); CHECK_EQ(due(d, 9), "A"); CHECK_EQ(due(d, 20), "");
}
TEST(a_deadline_can_move_to_an_earlier_tick)
{
    Deadlines d; d.set("A", 50); d.set("B", 40); d.set("A", 5);
    CHECK_EQ(next(d), "5"); CHECK_EQ(due(d, 5), "A"); CHECK_EQ(due(d, 100), "B");
}
TEST(the_earliest_comes_first_whatever_the_order_of_the_sets)
{
    Deadlines d; const int ticks[] = { 40, 10, 90, 30, 70, 20, 100, 60, 80, 50 };
    for (int t : ticks) d.set("at" + std::to_string(t), t);
    CHECK_EQ(due(d, 55), "at10 at20 at30 at40 at50"); CHECK_EQ(due(d, 1000), "at60 at70 at80 at90 at100");
}
TEST(with_the_same_tick_the_first_set_comes_first)
{
    Deadlines d; for (const char *id : { "k", "c", "x", "a", "m", "b", "z", "d", "y", "e" }) d.set(id, 5);
    CHECK_EQ(due(d, 5), "k c x a m b z d y e");
}
TEST(an_id_that_moves_to_a_tick_comes_after_those_that_are_there)
{
    Deadlines d; d.set("A", 5); d.set("B", 7); d.set("C", 7); d.set("A", 7);
    CHECK_EQ(due(d, 7), "B C A");
}
TEST(a_cancelled_deadline_is_never_due)
{
    Deadlines d; d.set("A", 5); d.set("B", 7); d.cancel("A");
    CHECK_EQ(next(d), "7"); CHECK_EQ(due(d, 10), "B"); CHECK_EQ(next(d), "nothing");
}
TEST(to_cancel_what_has_no_deadline_does_nothing)
{
    Deadlines d; d.cancel("A"); d.set("A", 5); d.set("B", 6);
    CHECK_EQ(due(d, 5), "A"); d.cancel("A"); d.cancel("C"); CHECK_EQ(due(d, 6), "B");
}
TEST(an_id_that_is_set_again_after_a_cancel_has_only_the_new_deadline)
{
    Deadlines d; d.set("A", 5); d.cancel("A"); d.set("A", 9);
    CHECK_EQ(next(d), "9"); CHECK_EQ(due(d, 5), ""); CHECK_EQ(due(d, 9), "A"); CHECK_EQ(due(d, 10), "");
    d.set("B", 20); d.cancel("B"); d.set("B", 15); CHECK_EQ(due(d, 15), "B"); CHECK_EQ(due(d, 20), "");
}
TEST(an_id_can_be_set_again_after_it_was_due)
{
    Deadlines d; d.set("A", 5); d.set("A", 3); CHECK_EQ(due(d, 3), "A");
    d.set("A", 8); CHECK_EQ(due(d, 5), ""); CHECK_EQ(due(d, 8), "A");
}
TEST(ticks_can_be_large)
{
    Deadlines d; d.set("late", 5'000'000'000); d.set("later", 9'000'000'000'000'000'000); d.set("early", 3);
    CHECK_EQ(due(d, 4'000'000'000), "early"); CHECK_EQ(next(d), "5000000000"); CHECK_EQ(due(d, 5'000'000'000), "late");
}
TEST(a_deadline_that_moves_all_the_time_needs_no_more_space)
{
    Deadlines d; d.set("B", 2'000'000); long before = heap.bytes;
    for (Tick t = 0; t < 1'000'000; t++) d.set("A", 1000 + t);
    CHECK(heap.bytes - before < 100'000);
    CHECK_EQ(next(d), "1000999"); CHECK_EQ(due(d, 3'000'000), "A B");
}
TEST_WITHIN(a_hundred_thousand_deadlines_are_quick, 4)
{
    Deadlines d; const Tick n = 100'000;
    for (Tick t = 0; t < n; t++) d.set(std::to_string(t), (t * 7919) % n);
    for (Tick t = 0; t < n; t++) { std::vector<std::string> ids = d.due(t); CHECK_EQ(ids.size(), 1u); CHECK_EQ(std::stoll(ids[0]) * 7919 % n, t); }
}

static bool readable(const Timer &timer, std::chrono::milliseconds wait) { pollfd p{ timer.descriptor(), POLLIN, 0 }; return poll(&p, 1, static_cast<int>(wait.count())) == 1 && p.revents == POLLIN; }
/* Waits for the timer, and says how many milliseconds after this moment it came: less than 0 would be too early. */
static double late(const Timer &timer, Clock::time_point when) { CHECK(readable(timer, 2000ms)); return std::chrono::duration<double, std::milli>(Clock::now() - when).count(); }

TEST(a_timer_that_was_not_set_is_quiet)
{
    Timer timer; CHECK(timer.descriptor() >= 0); CHECK(!readable(timer, 20ms));
}
TEST(the_timer_comes_at_its_moment)
{
    Timer timer; auto when = Clock::now() + 40ms; timer.set(when);
    CHECK(!readable(timer, 0ms)); double ms = late(timer, when); CHECK(ms >= 0); CHECK(ms < 500);
}
TEST(a_moment_that_is_over_comes_at_once)
{
    Timer timer;
    timer.set(Clock::now() - 1s); CHECK(readable(timer, 500ms));
    timer.set(Clock::now()); CHECK(readable(timer, 500ms));
    timer.set(Clock::time_point{}); CHECK(readable(timer, 500ms)); /* long over: the moment 0 of this clock */
}
TEST(the_last_moment_that_was_set_counts)
{
    Timer timer; auto when = Clock::now() + 60ms;
    timer.set(when - 50ms); timer.set(when); CHECK(late(timer, when) >= 0);
    when = Clock::now() + 30ms;
    timer.set(when + 5s); timer.set(when); double ms = late(timer, when); CHECK(ms >= 0); CHECK(ms < 1000);
}
TEST(without_a_moment_the_timer_is_quiet)
{
    Timer timer; timer.set(Clock::now() + 20ms); timer.set({}); CHECK(!readable(timer, 50ms));
    timer.set(Clock::now()); CHECK(readable(timer, 500ms)); timer.set({}); CHECK(!readable(timer, 10ms));
}
TEST(a_new_moment_makes_a_readable_timer_quiet_until_then)
{
    Timer timer; timer.set(Clock::now()); CHECK(readable(timer, 500ms));
    auto when = Clock::now() + 40ms; timer.set(when); CHECK(!readable(timer, 0ms)); CHECK(late(timer, when) >= 0);
}
TEST(one_timer_serves_all_deadlines)
{
    Deadlines d; Timer timer; std::string order; const auto start = Clock::now();
    auto tick = [&](Clock::time_point t) { return std::chrono::floor<std::chrono::milliseconds>(t - start).count(); };
    d.set("A", 20); d.set("B", 50); d.set("C", 35); d.set("D", 40); d.set("A", 65); d.cancel("D");
    while (std::optional<Tick> next = d.next()) {
        timer.set(start + std::chrono::milliseconds(*next)); CHECK(readable(timer, 2000ms));
        std::string ids = due(d, tick(Clock::now())); CHECK(!ids.empty()); order += (order.empty() ? "" : " ") + ids;
    }
    CHECK_EQ(order, "C B A"); CHECK(tick(Clock::now()) >= 65);
}
TEST(a_timer_leaves_nothing_open)
{
    int before = dup(0); close(before);
    for (int i = 0; i < 20; i++) { Timer timer; timer.set(Clock::now()); CHECK(readable(timer, 500ms)); }
    int after = dup(0); close(after); CHECK_EQ(after, before);
}

} // namespace tests
