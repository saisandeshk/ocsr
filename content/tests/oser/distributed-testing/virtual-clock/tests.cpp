#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <functional>
#include <map>
#include <set>
#include <string>
#include <vector>

namespace tests {

using Names = std::vector<std::string>;

static void nothing() {}
/* The trace, one event after the other: "10 a, 20 b". */
static std::string shown(const Simulator &s)
{
    std::string all;
    for (const Delivery &d : s.trace())
        all += (all.empty() ? "" : ", ") + std::to_string(d.time) + " " + d.what;
    return all;
}
/* Everything that a trace says. */
static std::string complete(const Simulator &s)
{
    std::string all;
    for (const Delivery &d : s.trace())
        all += std::to_string(d.time) + " #" + std::to_string(d.sequence) + " " + std::to_string(static_cast<int>(d.kind)) + " node " +
               std::to_string(d.node) + " " + d.what + "\n";
    return all;
}

TEST(events_come_in_the_order_of_their_times)
{
    Simulator s(1);
    s.after(30, Kind::Message, 0, "c", nothing);
    s.after(10, Kind::Message, 1, "a", nothing);
    s.after(20, Kind::Message, 2, "b", nothing);
    while (s.step()) {}
    CHECK_EQ(shown(s), "10 a, 20 b, 30 c");
}
TEST(time_jumps_to_the_next_event)
{
    Simulator s(1);
    CHECK_EQ(s.now(), 0);
    s.after(400, Kind::Timer, 0, "a", nothing);
    s.after(1000, Kind::Timer, 0, "b", nothing);
    CHECK_EQ(s.now(), 0);
    CHECK(s.step());
    CHECK_EQ(s.now(), 400);
    CHECK(s.step());
    CHECK_EQ(s.now(), 1000);
    CHECK(!s.step());
    CHECK_EQ(s.now(), 1000);
}
TEST(an_action_runs_once_at_the_time_of_its_event)
{
    Simulator s(1);
    std::vector<long long> times;
    s.after(20, Kind::Timer, 0, "b", [&] { times.push_back(s.now()); });
    s.after(10, Kind::Timer, 0, "a", [&] { times.push_back(s.now()); });
    CHECK_EQ(times.size(), 0u);
    while (s.step()) {}
    CHECK_EQ(times, (std::vector<long long>{10, 20}));
}
TEST(an_action_can_schedule_more)
{
    Simulator s(1);
    int left = 5;
    std::function<void()> beat = [&] {
        if (--left > 0)
            s.after(50, Kind::Timer, 0, "beat", beat);
    };
    s.after(50, Kind::Timer, 0, "beat", beat);
    s.after(120, Kind::Request, 0, "put", nothing);
    while (s.step()) {}
    CHECK_EQ(shown(s), "50 beat, 100 beat, 120 put, 150 beat, 200 beat, 250 beat");
}
TEST(ties_come_in_the_order_in_which_they_were_scheduled)
{
    Simulator s(1);
    std::string want;
    for (int i = 0; i < 20; i++) {
        s.after(10, Kind::Message, i % 3, std::to_string(i), nothing);
        want += (i ? ", 10 " : "10 ") + std::to_string(i);
    }
    while (s.step()) {}
    CHECK_EQ(shown(s), want);
}
TEST(the_other_order_of_ties)
{
    Simulator s(1, Ties::LaterFirst);
    s.after(20, Kind::Message, 0, "e", nothing);
    for (const char *name : {"a", "b", "c", "d"})
        s.after(10, Kind::Message, 0, name, nothing);
    while (s.step()) {}
    CHECK_EQ(shown(s), "10 d, 10 c, 10 b, 10 a, 20 e");
}
TEST(events_without_a_delay)
{
    for (Ties ties : {Ties::EarlierFirst, Ties::LaterFirst}) {
        Simulator s(1, ties);
        s.after(10, Kind::Message, 0, "a", [&] { s.after(0, Kind::Message, 1, "now", nothing); });
        s.after(5, Kind::Message, 0, "x", [&] { s.after(5, Kind::Message, 0, "b", nothing); });
        while (s.step()) {}
        CHECK_EQ(shown(s), ties == Ties::EarlierFirst ? "5 x, 10 a, 10 b, 10 now" : "5 x, 10 b, 10 a, 10 now");
    }
}
TEST(what_is_due_at_the_end_still_comes)
{
    Simulator s(1);
    s.after(10, Kind::Message, 0, "a", nothing);
    s.after(20, Kind::Message, 0, "b", [&] { s.after(0, Kind::Message, 0, "c", nothing); });
    s.after(21, Kind::Message, 0, "d", nothing);
    s.run_until(20);
    CHECK_EQ(shown(s), "10 a, 20 b, 20 c");
    s.run_until(21);
    CHECK_EQ(shown(s), "10 a, 20 b, 20 c, 21 d");
}
TEST(time_passes_without_events_too)
{
    Simulator s(1);
    s.run_until(100);
    CHECK_EQ(s.now(), 100);
    s.after(10, Kind::Timer, 0, "a", nothing);
    s.run_until(105);
    CHECK_EQ(s.now(), 105);
    CHECK_EQ(s.trace().size(), 0u);
    s.run_until(200);
    CHECK_EQ(shown(s), "110 a");
    CHECK_EQ(s.now(), 200);
}
TEST(a_year_passes_at_once)
{
    Simulator s(1);
    const long long year = 365LL * 24 * 3600 * 1000;
    s.after(year, Kind::Timer, 0, "a", nothing);
    CHECK(s.step());
    CHECK_EQ(s.now(), year);
}
TEST(the_trace_says_everything_about_a_delivery)
{
    Simulator s(1);
    s.after(20, Kind::Request, 2, "put x", nothing);
    s.after(10, Kind::Timer, 1, "election", nothing);
    s.after(30, Kind::Message, 0, "not yet", nothing);
    s.run_until(25);
    CHECK_EQ(s.trace().size(), 2u);
    const Delivery &a = s.trace()[0], &b = s.trace()[1];
    CHECK_EQ(a.time, 10);
    CHECK_EQ(a.sequence, 1);
    CHECK(a.kind == Kind::Timer);
    CHECK_EQ(a.node, 1);
    CHECK_EQ(a.what, "election");
    CHECK_EQ(b.sequence, 0);
    CHECK(b.kind == Kind::Request);
    CHECK_EQ(b.node, 2);
}
TEST(random_numbers_stay_in_their_range_and_reach_all_of_it)
{
    Simulator s(7);
    std::set<int> seen;
    for (int i = 0; i < 1000; i++) {
        int n = s.random(150, 155);
        CHECK(n >= 150 && n <= 155);
        seen.insert(n);
    }
    CHECK_EQ(seen.size(), 6u);
    CHECK_EQ(s.random(3, 3), 3);
}
TEST(the_same_seed_gives_the_same_numbers)
{
    auto draw = [](Simulator &s) {
        std::vector<int> all;
        for (int i = 0; i < 20; i++)
            all.push_back(s.random(0, 1000000));
        return all;
    };
    Simulator first(1), other(2);
    std::vector<int> numbers = draw(first);
    CHECK(draw(other) != numbers);
    Simulator again(1);
    CHECK_EQ(draw(again), numbers);
}
TEST(two_simulators_do_not_disturb_each_other)
{
    Simulator alone(1), a(1), b(2);
    std::vector<int> want, got;
    for (int i = 0; i < 20; i++)
        want.push_back(alone.random(0, 1000000));
    CHECK(std::set<int>(want.begin(), want.end()).size() > 10);
    for (int i = 0; i < 20; i++) {
        got.push_back(a.random(0, 1000000));
        b.random(0, 1000000);
    }
    CHECK_EQ(got, want);
}

/* The heartbeat of node 0 takes 50 ms and arrives when the timer of node 1 runs out. Returns who was first. */
static std::string race(Ties ties)
{
    Simulator s(1, ties);
    std::string result;
    s.after(150, Kind::Timer, 1, "timeout", [&] { result += result.empty() ? "election" : ""; });
    s.after(100, Kind::Timer, 0, "beat", [&] {
        s.after(50, Kind::Message, 1, "heartbeat", [&] { result += result.empty() ? "still a follower" : ""; });
    });
    s.run_until(1000);
    return result;
}
TEST(a_timeout_and_a_heartbeat_at_the_same_moment)
{
    CHECK_EQ(race(Ties::EarlierFirst), "election");
    CHECK_EQ(race(Ties::LaterFirst), "still a follower");
    CHECK_EQ(race(Ties::EarlierFirst), "election");
}

/* Three nodes. The leader sends heartbeats that take a while, and is silent from 1000 on. A follower who hears nothing for
   150 to 300 ms takes over. */
static std::string cluster(unsigned seed)
{
    Simulator s(seed);
    int leader = 0;
    std::map<int, int> heard;
    std::function<void()> beat;
    std::function<void(int)> wait = [&](int node) {
        int before = ++heard[node];
        s.after(s.random(150, 300), Kind::Timer, node, "timeout", [&, node, before] {
            if (heard[node] == before && leader != node) {
                leader = node;
                beat();
            }
        });
    };
    beat = [&] {
        int from = leader;
        for (int node = 0; node < 3; node++)
            if (node != from)
                s.after(s.random(1, 40), Kind::Message, node, "heartbeat of " + std::to_string(from), [&, node] { wait(node); });
        s.after(50, Kind::Timer, from, "beat", [&, from] {
            if (from == leader && (from != 0 || s.now() < 1000))
                beat();
        });
    };
    wait(1);
    wait(2);
    beat();
    s.run_until(2000);
    CHECK(leader != 0);
    CHECK_EQ(s.now(), 2000);
    return complete(s);
}
TEST(a_run_of_three_nodes_can_be_repeated)
{
    std::string first = cluster(42);
    CHECK(first.size() > 1000);
    CHECK(cluster(43) != first);
    CHECK(cluster(42) == first);
}

} // namespace tests
