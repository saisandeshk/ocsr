#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <atomic>
#include <memory>
#include <poll.h>
#include <string>
#include <thread>
#include <vector>

namespace tests { /* so that no name here gets in the way of yours */

static double now(clockid_t clock) { timespec t; clock_gettime(clock, &t); return static_cast<double>(t.tv_sec) * 1e3 + static_cast<double>(t.tv_nsec) / 1e6; }
static bool readable(const Jobs &jobs, int milliseconds) { pollfd p{ jobs.descriptor(), POLLIN, 0 }; return poll(&p, 1, milliseconds) == 1 && p.revents == POLLIN; }
static void a_moment() { usleep(20000); }

/* Work that says when it has begun, and does not end before it may. */
struct Gate {
    std::atomic<bool> begun = false, open = false;
    std::function<std::string()> then(std::string text) { return [this, text] { begun = true; begun.notify_all(); open.wait(false); return text; }; }
    void wait_for_begin() { begun.wait(false); }
    void let_go() { open = true; open.notify_all(); }
};
static std::function<std::string()> gives(std::string text) { return [text] { return text; }; }

static std::string shown(const std::vector<Result> &results) { std::string s; for (const Result &r : results) s += (s.empty() ? "" : " ") + std::to_string(r.number) + ":" + r.text; return s; }
/* Lets the descriptor wake it, and delivers, until there are so many results: "1:a 2:b". */
static std::string next(Jobs &jobs, std::size_t n)
{
    std::vector<Result> all;
    while (all.size() < n) { bool the_descriptor_becomes_readable = readable(jobs, 2000); CHECK(the_descriptor_becomes_readable); for (Result &r : jobs.deliver()) all.push_back(std::move(r)); }
    return shown(all);
}
/* What comes without waiting for a wakeup. */
static std::string at_once(Jobs &jobs) { return shown(jobs.deliver()); }

TEST(the_descriptor_tells_that_a_job_is_done)
{
    Jobs jobs(4);
    CHECK(jobs.submit(1, gives("a"))); CHECK(readable(jobs, 2000));
    CHECK_EQ(at_once(jobs), "1:a"); CHECK_EQ(at_once(jobs), "");
}
TEST(nothing_is_delivered_while_the_work_goes_on)
{
    Gate g; Jobs jobs(4); CHECK_EQ(at_once(jobs), ""); CHECK(!readable(jobs, 0));
    jobs.submit(1, g.then("a")); g.wait_for_begin();
    CHECK(!readable(jobs, 20)); CHECK_EQ(at_once(jobs), "");
    g.let_go(); CHECK_EQ(next(jobs, 1), "1:a");
}
TEST(a_job_that_is_done_early_waits_for_the_one_before_it)
{
    Gate g; Jobs jobs(4); jobs.submit(1, g.then("slow")); jobs.submit(2, gives("quick"));
    a_moment(); CHECK_EQ(at_once(jobs), "");
    g.let_go(); CHECK_EQ(next(jobs, 2), "1:slow 2:quick");
}
TEST(the_order_is_that_of_the_submits_and_not_of_the_numbers)
{
    Gate g; Jobs jobs(4); jobs.submit(9, g.then("a")); jobs.submit(3, gives("b")); jobs.submit(5, gives("c"));
    a_moment(); g.let_go(); CHECK_EQ(next(jobs, 3), "9:a 3:b 5:c");
}
TEST(one_wakeup_can_stand_for_many_results)
{
    Jobs jobs(10); for (int i = 0; i < 10; i++) jobs.submit(i, gives("x"));
    a_moment(); /* now they are all done, most likely, and nobody has looked at the descriptor */
    CHECK_EQ(next(jobs, 10), "0:x 1:x 2:x 3:x 4:x 5:x 6:x 7:x 8:x 9:x");
    CHECK(!readable(jobs, 10)); CHECK_EQ(at_once(jobs), "");
}
TEST(the_descriptor_is_quiet_after_a_result_that_has_to_wait)
{
    Gate g; Jobs jobs(4); jobs.submit(1, g.then("a")); jobs.submit(2, gives("b"));
    a_moment(); CHECK_EQ(at_once(jobs), "");
    a_moment(); CHECK_EQ(at_once(jobs), ""); CHECK(!readable(jobs, 20)); /* or the loop would never sleep */
    g.let_go(); CHECK_EQ(next(jobs, 2), "1:a 2:b");
}
TEST(the_two_workers_work_at_the_same_time)
{
    Gate a, b; Jobs jobs(4);
    jobs.submit(1, a.then("a")); jobs.submit(2, b.then("b"));
    a.wait_for_begin(); b.wait_for_begin(); a.let_go(); b.let_go();
    CHECK_EQ(next(jobs, 2), "1:a 2:b");
}

TEST(a_cancelled_job_holds_nobody_up)
{
    Gate g; Jobs jobs(4); jobs.submit(1, g.then("a")); jobs.submit(2, gives("b"));
    jobs.cancel(1); CHECK_EQ(next(jobs, 1), "2:b"); g.let_go();
}
TEST(a_cancel_wakes_the_loop_when_the_next_job_is_done_already)
{
    Gate g; Jobs jobs(4); jobs.submit(1, g.then("a")); jobs.submit(2, gives("b"));
    a_moment(); CHECK_EQ(at_once(jobs), ""); /* the wakeup for job 2 is used up now */
    jobs.cancel(1); CHECK_EQ(next(jobs, 1), "2:b"); g.let_go();
}
TEST(a_cancelled_result_never_comes_out)
{
    Gate g; Jobs jobs(4); jobs.submit(1, g.then("a")); g.wait_for_begin(); jobs.cancel(1); g.let_go();
    a_moment(); CHECK_EQ(at_once(jobs), "");
    jobs.submit(2, gives("b")); CHECK_EQ(next(jobs, 1), "2:b");
}
TEST(a_job_can_be_cancelled_after_it_is_done)
{
    Gate g; Jobs jobs(4); jobs.submit(1, g.then("a")); jobs.submit(2, gives("b")); jobs.submit(3, gives("c"));
    a_moment(); CHECK_EQ(at_once(jobs), ""); jobs.cancel(2);
    g.let_go(); CHECK_EQ(next(jobs, 2), "1:a 3:c");
}
TEST(work_that_is_cancelled_before_it_begins_is_never_called)
{
    Gate a, b; std::atomic<int> calls = 0; Jobs jobs(4);
    jobs.submit(1, a.then("a")); jobs.submit(2, b.then("b")); a.wait_for_begin(); b.wait_for_begin();
    jobs.submit(3, [&] { calls++; return std::string("c"); }); jobs.cancel(3);
    a.let_go(); b.let_go(); jobs.submit(4, gives("d"));
    CHECK_EQ(next(jobs, 3), "1:a 2:b 4:d"); CHECK_EQ(calls.load(), 0);
}
TEST(a_late_result_is_not_taken_for_the_new_job_with_its_number)
{
    Gate before, after; Jobs jobs(4);
    jobs.submit(5, before.then("old")); before.wait_for_begin(); jobs.cancel(5);
    jobs.submit(5, after.then("new")); after.wait_for_begin();
    before.let_go(); a_moment(); CHECK_EQ(at_once(jobs), "");
    after.let_go(); CHECK_EQ(next(jobs, 1), "5:new");
}
TEST(a_late_result_does_not_come_after_the_new_job_with_its_number)
{
    Gate before; Jobs jobs(4);
    jobs.submit(5, before.then("old")); before.wait_for_begin(); jobs.cancel(5);
    jobs.submit(5, gives("new")); CHECK_EQ(next(jobs, 1), "5:new");
    before.let_go(); a_moment(); CHECK_EQ(at_once(jobs), "");
    jobs.submit(5, gives("newer")); CHECK_EQ(next(jobs, 1), "5:newer");
}

TEST(when_enough_jobs_are_in_hand_another_one_is_refused_at_once)
{
    Gate g; std::atomic<int> calls = 0; Jobs jobs(3);
    CHECK(jobs.submit(1, g.then("a"))); CHECK(jobs.submit(2, g.then("b"))); CHECK(jobs.submit(3, gives("c")));
    double start = now(CLOCK_MONOTONIC);
    CHECK(!jobs.submit(4, [&] { calls++; return std::string("d"); })); CHECK(now(CLOCK_MONOTONIC) - start < 1000);
    g.let_go(); CHECK_EQ(next(jobs, 3), "1:a 2:b 3:c");
    a_moment(); CHECK_EQ(calls.load(), 0); CHECK_EQ(at_once(jobs), "");
    CHECK(jobs.submit(4, gives("d"))); CHECK_EQ(next(jobs, 1), "4:d");
}
TEST(results_that_wait_for_their_turn_are_in_hand_too)
{
    Gate g; Jobs jobs(3); jobs.submit(1, g.then("a")); jobs.submit(2, gives("b")); jobs.submit(3, gives("c"));
    a_moment(); CHECK_EQ(at_once(jobs), ""); CHECK(!jobs.submit(4, gives("d")));
    g.let_go(); CHECK_EQ(next(jobs, 3), "1:a 2:b 3:c"); CHECK(jobs.submit(4, gives("d")));
}
TEST(a_cancel_makes_room)
{
    Gate g; Jobs jobs(2); jobs.submit(1, g.then("a")); jobs.submit(2, g.then("b")); CHECK(!jobs.submit(3, gives("c")));
    jobs.cancel(2); CHECK(jobs.submit(3, gives("c")));
    g.let_go(); CHECK_EQ(next(jobs, 2), "1:a 3:c");
}
TEST(five_thousand_jobs)
{
    Jobs jobs(16); std::vector<std::atomic<int>> calls(5000); int given = 0, taken = 0;
    while (taken < 5000) {
        while (given < 5000 && jobs.submit(given % 40, [&calls, given] { calls[static_cast<std::size_t>(given)]++; return std::to_string(given); })) given++;
        bool the_descriptor_becomes_readable = readable(jobs, 2000); CHECK(the_descriptor_becomes_readable);
        for (const Result &r : jobs.deliver()) { CHECK_EQ(r.number, taken % 40); CHECK_EQ(r.text, std::to_string(taken)); taken++; }
    }
    for (auto &n : calls) CHECK_EQ(n.load(), 1);
}
TEST(workers_with_nothing_to_do_sleep)
{
    Jobs jobs(4); jobs.submit(1, gives("a")); CHECK_EQ(next(jobs, 1), "1:a");
    double before = now(CLOCK_PROCESS_CPUTIME_ID); usleep(100000);
    CHECK(now(CLOCK_PROCESS_CPUTIME_ID) - before < 30); /* milliseconds, of a hundred */
}
TEST(the_end_waits_for_work_that_has_begun_and_begins_no_other)
{
    Gate a, b; std::atomic<int> ended = 0, calls = 0; std::jthread later;
    {
        Jobs jobs(5);
        for (Gate *g : { &a, &b }) { jobs.submit(g == &a ? 1 : 2, [&ended, work = g->then("")] { work(); usleep(5000); ended++; return std::string(); }); g->wait_for_begin(); }
        for (int i = 3; i < 6; i++) jobs.submit(i, [&] { calls++; return std::string(); });
        later = std::jthread([&] { a_moment(); a.let_go(); a_moment(); b.let_go(); });
    }
    CHECK_EQ(ended.load(), 2); a_moment(); CHECK_EQ(calls.load(), 0);
}
TEST(nothing_stays_open)
{
    int before = dup(0); close(before);
    for (int i = 0; i < 20; i++) { Jobs jobs(2); jobs.submit(1, gives("a")); CHECK_EQ(next(jobs, 1), "1:a"); }
    int after = dup(0); close(after); CHECK_EQ(after, before);
}

} // namespace tests
