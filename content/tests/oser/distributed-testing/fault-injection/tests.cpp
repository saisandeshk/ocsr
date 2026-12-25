#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <functional>
#include <map>
#include <memory>
#include <set>
#include <string>
#include <vector>

namespace tests {

using Lines = std::vector<std::string>;

/* What the nodes have heard: "5 node 1: hello #2" is the second thing that the process on node 1 has heard since it started. */
static Lines heard;

/* Listens, and counts in its memory. */
class Listener : public Process {
public:
    Listener(Cluster &c, int node) : cluster(c), node(node) {}
    void receive(int, const std::string &text) override { hear(text); }
    void timer(const std::string &name) override { hear(name); }

private:
    void hear(const std::string &what)
    {
        heard.push_back(std::to_string(cluster.now()) + " node " + std::to_string(node) + ": " + what + " #" + std::to_string(++count));
    }
    Cluster &cluster;
    int node, count = 0;
};
static std::unique_ptr<Process> listen(Cluster &c, int node) { return std::make_unique<Listener>(c, node); }

/* The events of a trace with their logical times: "0 sends 1, 1 receives 2". */
static std::string logical(const Cluster &c)
{
    std::string all;
    for (const Record &r : c.trace())
        all += (all.empty() ? "" : ", ") + std::to_string(r.node) +
               (r.kind == Record::Send ? " sends " : r.kind == Record::Receive ? " receives " : " wakes ") + std::to_string(r.logical);
    return all;
}

TEST(a_message_arrives_after_its_delay)
{
    Cluster c(3, listen);
    c.send(0, 1, "a");
    c.run_until(0);
    CHECK_EQ(heard, Lines{});
    c.run_until(10);
    CHECK_EQ(heard, Lines{"1 node 1: a #1"});
    CHECK_EQ(c.now(), 10);
}
TEST(a_timer_runs_out_on_its_node)
{
    Cluster c(2, listen);
    c.set_timer(1, 50, "b");
    c.set_timer(0, 20, "a");
    c.run_until(49);
    CHECK_EQ(heard, Lines{"20 node 0: a #1"});
    c.run_until(50);
    CHECK_EQ(heard, (Lines{"20 node 0: a #1", "50 node 1: b #1"}));
}
TEST(a_cut_goes_in_one_direction)
{
    Cluster c(3, listen);
    c.cut(0, 1);
    c.send(0, 1, "lost");
    c.send(1, 0, "a");
    c.send(0, 2, "b");
    c.run_until(10);
    CHECK_EQ(heard, (Lines{"1 node 0: a #1", "1 node 2: b #1"}));
}
TEST(a_link_works_again_but_brings_nothing_back)
{
    Cluster c(2, listen);
    c.cut(0, 1);
    c.send(0, 1, "lost");
    c.restore(0, 1);
    c.send(0, 1, "a");
    c.run_until(10);
    CHECK_EQ(heard, Lines{"1 node 1: a #1"});
}
TEST(what_is_under_way_arrives_despite_a_cut)
{
    Cluster c(2, listen);
    c.set_delay(0, 1, 100);
    c.send(0, 1, "a");
    c.run_until(50);
    c.cut(0, 1);
    c.run_until(200);
    CHECK_EQ(heard, Lines{"100 node 1: a #1"});
}
TEST(a_delayed_message_is_overtaken)
{
    Cluster c(2, listen);
    c.set_delay(0, 1, 100);
    c.send(0, 1, "slow");
    c.set_delay(0, 1, 5);
    c.send(0, 1, "fast");
    c.send(1, 0, "other way");
    c.run_until(200);
    CHECK_EQ(heard, (Lines{"1 node 0: other way #1", "5 node 1: fast #1", "100 node 1: slow #2"}));
}
TEST(a_message_arrives_twice)
{
    Cluster c(2, listen);
    c.set_twice(0, 1, true);
    c.send(0, 1, "a");
    c.send(1, 0, "b");
    c.set_twice(0, 1, false);
    c.send(0, 1, "c");
    c.run_until(10);
    CHECK_EQ(heard.size(), 4u);
    CHECK_EQ(std::multiset<std::string>(heard.begin(), heard.end()),
             (std::multiset<std::string>{"1 node 1: a #1", "1 node 1: a #2", "1 node 0: b #1", "1 node 1: c #3"}));
}
TEST(a_paused_node_hears_everything_later_and_keeps_its_memory)
{
    Cluster c(3, listen);
    c.send(0, 1, "a");
    c.run_until(5);
    c.set_timer(1, 10, "timer");
    c.pause(1);
    c.send(0, 1, "b");
    c.run_until(12);
    c.send(2, 0, "others go on");
    c.run_until(20);
    c.send(0, 1, "c");
    c.run_until(100);
    CHECK_EQ(heard, (Lines{"1 node 1: a #1", "13 node 0: others go on #1"}));
    c.resume(1);
    c.run_until(200);
    CHECK_EQ(heard, (Lines{"1 node 1: a #1", "13 node 0: others go on #1", "100 node 1: b #2", "100 node 1: timer #3", "100 node 1: c #4"}));
}
TEST(a_crash_ends_the_process_and_keeps_the_disk)
{
    int started = 0;
    Cluster c(2, [&](Cluster &cluster, int node) {
        started++;
        if (node == 1)
            cluster.disk(1)["starts"] += "I";
        return listen(cluster, node);
    });
    CHECK_EQ(started, 2);
    c.send(0, 1, "a");
    c.run_until(5);
    c.crash(1);
    CHECK_EQ(started, 2);
    c.restart(1);
    CHECK_EQ(started, 3);
    c.send(0, 1, "b");
    c.run_until(10);
    CHECK_EQ(heard, (Lines{"1 node 1: a #1", "6 node 1: b #1"}));
    CHECK_EQ(c.disk(1)["starts"], "II");
    CHECK_EQ(c.disk(0).size(), 0u);
}
TEST(what_arrives_at_a_node_that_is_down_is_lost)
{
    Cluster c(2, listen);
    c.crash(1);
    c.send(0, 1, "lost");
    c.run_until(5);
    c.restart(1);
    c.run_until(10);
    CHECK_EQ(heard, Lines{});
    c.send(0, 1, "a");
    c.run_until(20);
    CHECK_EQ(heard, Lines{"11 node 1: a #1"});
}
TEST(a_delayed_reply_crosses_a_restart)
{
    Cluster c(2, listen);
    c.set_delay(1, 0, 100);
    c.send(1, 0, "reply");
    c.run_until(10);
    c.crash(0);
    c.crash(1);
    c.run_until(20);
    c.restart(0);
    c.run_until(200);
    CHECK_EQ(heard, Lines{"100 node 0: reply #1"});
}
TEST(the_timers_of_a_process_end_with_it)
{
    Cluster c(1, listen);
    c.set_timer(0, 50, "while it is down");
    c.set_timer(0, 100, "after the restart");
    c.run_until(10);
    c.crash(0);
    c.run_until(60);
    c.restart(0);
    c.set_timer(0, 10, "new");
    c.run_until(200);
    CHECK_EQ(heard, Lines{"70 node 0: new #1"});
}
TEST(a_wall_clock_can_be_set_and_a_deadline_does_not_care)
{
    Cluster c(2, listen);
    c.set_offset(1, 5000);
    CHECK_EQ(c.wall(1), 5000);
    c.set_timer(1, 100, "deadline");
    c.run_until(60);
    CHECK_EQ(c.wall(1), 5060);
    c.set_offset(1, -3000);
    CHECK_EQ(c.wall(1), -2940);
    CHECK_EQ(c.wall(0), 60);
    CHECK_EQ(c.now(), 60);
    c.run_until(100);
    CHECK_EQ(heard, Lines{"100 node 1: deadline #1"});
}
TEST(a_logical_clock_counts_events_and_follows_messages)
{
    Cluster c(3, listen);
    c.send(0, 1, "a");
    c.send(0, 1, "b");
    c.run_until(5);
    CHECK_EQ(logical(c), "0 sends 1, 0 sends 2, 1 receives 2, 1 receives 3");
    c.send(2, 1, "c");
    c.run_until(10);
    c.set_timer(1, 1, "timer");
    c.run_until(20);
    c.send(1, 2, "d");
    c.run_until(30);
    CHECK_EQ(logical(c), "0 sends 1, 0 sends 2, 1 receives 2, 1 receives 3, 2 sends 1, 1 receives 4, 1 wakes 5, 1 sends 6, 2 receives 7");
}
TEST(a_message_carries_the_time_at_which_it_was_sent)
{
    Cluster c(2, listen);
    c.set_delay(0, 1, 50);
    c.send(0, 1, "a");
    c.set_timer(0, 10, "one");
    c.set_timer(0, 20, "two");
    c.run_until(100);
    CHECK_EQ(logical(c), "0 sends 1, 0 wakes 2, 0 wakes 3, 1 receives 2");
}
TEST(a_crash_does_not_set_the_logical_clock_back)
{
    Cluster c(2, listen);
    for (int i = 0; i < 3; i++)
        c.send(0, 1, "a");
    c.crash(0);
    c.restart(0);
    c.send(0, 1, "b");
    CHECK_EQ(logical(c), "0 sends 1, 0 sends 2, 0 sends 3, 0 sends 4");
}
TEST(the_trace_shows_all_three_clocks)
{
    Cluster c(2, listen);
    c.set_offset(0, 700);
    c.set_offset(1, -20);
    c.run_until(100);
    c.send(0, 1, "a");
    c.run_until(200);
    CHECK_EQ(c.trace().size(), 2u);
    const Record &sent = c.trace()[0], &got = c.trace()[1];
    CHECK(sent.kind == Record::Send);
    CHECK_EQ(sent.node, 0);
    CHECK_EQ(sent.peer, 1);
    CHECK_EQ(sent.text, "a");
    CHECK_EQ(sent.time, 100);
    CHECK_EQ(sent.wall, 800);
    CHECK(got.kind == Record::Receive);
    CHECK_EQ(got.node, 1);
    CHECK_EQ(got.peer, 0);
    CHECK_EQ(got.time, 101);
    CHECK_EQ(got.wall, 81); /* by the wall clocks it came before it was sent */
    CHECK(got.logical > sent.logical);
}

/* Node 0 asks all nodes to accept a value until more than half have it. It asks again every 50 ms. */
class Voter : public Process {
public:
    Voter(Cluster &c, int node, int size) : cluster(c), node(node), size(size)
    {
        if (node == 0)
            timer("again");
    }
    void receive(int from, const std::string &text) override
    {
        if (text == "accept") {
            cluster.disk(node)["value"] = "x";
            cluster.send(node, from, "accepted");
        } else if (accepted.insert(from).second && 2 * (accepted.size() + 1) > static_cast<std::size_t>(size) && !done) {
            done = true;
            heard.push_back(std::to_string(cluster.now()) + " done");
        }
    }
    void timer(const std::string &) override
    {
        if (done)
            return;
        for (int to = 1; to < size; to++)
            cluster.send(node, to, "accept");
        cluster.set_timer(node, 50, "again");
    }

private:
    Cluster &cluster;
    int node, size;
    std::set<int> accepted;
    bool done = false;
};
TEST(a_majority_goes_on_as_soon_as_it_can_talk_again)
{
    Cluster c(5, [](Cluster &cluster, int node) { return std::make_unique<Voter>(cluster, node, 5); });
    for (int node = 1; node <= 3; node++)
        c.cut(node, 0); /* they hear the question, and their answer is lost */
    c.crash(4);
    c.run_until(1);
    c.set_offset(0, -100000);
    c.run_until(1010);
    CHECK_EQ(heard, Lines{});
    CHECK_EQ(c.disk(1)["value"], "x");
    c.restore(1, 0);
    c.run_until(1200);
    CHECK_EQ(heard, Lines{}); /* two of five are not enough */
    c.restore(2, 0);
    c.run_until(2000);
    CHECK_EQ(heard, Lines{"1202 done"});
}
/* Answers each message until it has gone back and forth ten times, and begins anew every 40 ms. */
class Player : public Process {
public:
    Player(Cluster &c, int node) : cluster(c), node(node) { cluster.set_timer(node, 7 + node, "serve"); }
    void receive(int from, const std::string &text) override
    {
        if (text.size() < 10)
            cluster.send(node, from, text + "x");
    }
    void timer(const std::string &) override
    {
        cluster.send(node, (node + 1) % 3, "");
        cluster.set_timer(node, 40, "serve");
    }

private:
    Cluster &cluster;
    int node;
};
static std::string play()
{
    Cluster c(3, [](Cluster &cluster, int node) { return std::make_unique<Player>(cluster, node); });
    c.set_twice(0, 1, true);
    c.set_delay(1, 2, 30);
    c.run_until(100);
    c.cut(2, 0);
    c.pause(1);
    c.run_until(150);
    c.resume(1);
    c.crash(2);
    c.run_until(200);
    c.restart(2);
    c.restore(2, 0);
    c.run_until(400);
    std::string all;
    std::map<int, int> last;
    for (const Record &r : c.trace()) {
        CHECK(r.logical > last[r.node]); /* on each node every event is later than the one before */
        last[r.node] = r.logical;
        all += std::to_string(r.time) + " " + std::to_string(r.node) + " " + std::to_string(r.peer) + " " + std::to_string(r.logical) + " " + r.text + "\n";
    }
    return all;
}
TEST(a_run_with_all_faults_can_be_repeated)
{
    std::string first = play();
    CHECK(first.size() > 1000);
    CHECK(play() == first);
}

} // namespace tests
