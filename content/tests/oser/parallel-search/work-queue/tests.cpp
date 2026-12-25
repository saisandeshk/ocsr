#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <atomic>
#include <dlfcn.h>
#include <memory>
#include <pthread.h>
#include <string>
#include <thread>
#include <vector>

/* Waiting can end without a reason. When `restless` is set, every second wait of a thread ends at once. */
static std::atomic<bool> restless;
extern "C" int pthread_cond_wait(pthread_cond_t *c, pthread_mutex_t *m)
{
    static auto real = reinterpret_cast<int (*)(pthread_cond_t *, pthread_mutex_t *)>(dlsym(RTLD_NEXT, "pthread_cond_wait"));
    static thread_local unsigned waits;
    return restless && waits++ % 2 == 0 ? 0 : real(c, m);
}
static double busy() { timespec t; clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &t); return t.tv_sec * 1e3 + t.tv_nsec / 1e6; }
static void a_moment() { usleep(20000); }
/* What comes out next: the number, or -1 for nothing. */
static int next(work_queue<int> &q) { return q.pop().value_or(-1); }

TEST(tickets_come_out_in_the_order_they_went_in)
{
    work_queue<int> q(3);
    CHECK(q.push(1)); CHECK(q.push(2)); CHECK(q.push(3));
    CHECK_EQ(next(q), 1); CHECK_EQ(next(q), 2);
    CHECK(q.push(4));
    CHECK_EQ(next(q), 3); CHECK_EQ(next(q), 4);
}
TEST(tickets_that_wait_when_it_is_closed_still_come_out)
{
    work_queue<int> q(5); q.push(4); q.push(5);
    q.close();
    CHECK_EQ(next(q), 4); CHECK_EQ(next(q), 5); CHECK_EQ(next(q), -1); CHECK_EQ(next(q), -1);
}
TEST(a_closed_queue_accepts_nothing)
{
    work_queue<int> q(5); q.push(1); q.close(); q.close();
    CHECK(!q.push(2));
    CHECK_EQ(next(q), 1); CHECK_EQ(next(q), -1);
}
TEST(a_consumer_waits_for_a_ticket)
{
    work_queue<int> q(2); std::atomic<int> got = 0;
    std::jthread consumer([&] { got = next(q); });
    a_moment(); CHECK_EQ(got.load(), 0);
    q.push(7); consumer.join();
    CHECK_EQ(got.load(), 7);
}
TEST(a_producer_waits_for_a_place)
{
    work_queue<int> q(1); q.push(1); std::atomic<bool> accepted = false;
    std::jthread producer([&] { accepted = q.push(2); });
    a_moment(); CHECK(!accepted);
    CHECK_EQ(next(q), 1); producer.join();
    CHECK(accepted);
    CHECK_EQ(next(q), 2);
}
TEST(closing_wakes_every_consumer)
{
    work_queue<int> q(2); std::atomic<int> without = 0;
    {
        std::vector<std::jthread> all; for (int i = 0; i < 4; i++) all.emplace_back([&] { if (next(q) == -1) without++; });
        a_moment(); CHECK_EQ(without.load(), 0);
        q.close();
    }
    CHECK_EQ(without.load(), 4);
}
TEST(closing_wakes_every_producer_and_takes_nothing_from_them)
{
    work_queue<int> q(1); q.push(1); std::atomic<int> refused = 0;
    {
        std::vector<std::jthread> all; for (int i = 0; i < 4; i++) all.emplace_back([&] { if (!q.push(9)) refused++; });
        a_moment(); q.close();
    }
    CHECK_EQ(refused.load(), 4);
    CHECK_EQ(next(q), 1); CHECK_EQ(next(q), -1);
}
TEST(who_wakes_up_without_a_reason_waits_again)
{
    restless = true;
    {
        work_queue<int> q(1); std::atomic<int> got = 0;
        std::jthread consumer([&] { got = next(q); });
        a_moment(); CHECK_EQ(got.load(), 0);
        q.push(7); consumer.join(); CHECK_EQ(got.load(), 7);
    }
    {
        work_queue<int> q(1); q.push(1); std::atomic<bool> done = false;
        std::jthread producer([&] { q.push(2); done = true; });
        a_moment(); CHECK(!done);
        CHECK_EQ(next(q), 1); CHECK_EQ(next(q), 2);
    }
}
TEST(who_waits_sleeps)
{
    work_queue<int> empty(1), full(1); full.push(1);
    std::jthread consumer([&] { empty.pop(); }), producer([&] { full.push(2); });
    a_moment(); double before = busy(); usleep(100000); double used = busy() - before;
    empty.close(); full.close();
    CHECK(used < 40);
}
/* Producers and consumers at the same time. Every ticket has a number of its own: each has to come out once. */
static void exchange(std::size_t capacity, int producers, int consumers, int each)
{
    work_queue<int> q(capacity); std::vector<std::vector<int>> got(consumers);
    {
        std::vector<std::jthread> eat; for (int c = 0; c < consumers; c++) eat.emplace_back([&, c] { while (auto x = q.pop()) got[c].push_back(*x); });
        { std::vector<std::jthread> make; for (int p = 0; p < producers; p++) make.emplace_back([&, p] { for (int i = 0; i < each; i++) q.push(p * each + i); }); }
        q.close();
    }
    std::vector<int> times(producers * each); std::size_t all = 0;
    for (auto &one : got) { all += one.size(); for (int x : one) times[x]++; }
    CHECK_EQ(all, producers * each);
    for (int t : times) CHECK_EQ(t, 1);
}
TEST(every_ticket_comes_out_once)
{
    exchange(8, 1, 1, 2000);
    exchange(8, 3, 3, 2000);
}
TEST(one_place_is_enough_for_many_threads)
{
    exchange(1, 4, 4, 1500);
    exchange(1, 1, 4, 1500);
    exchange(1, 4, 1, 1500);
}
TEST(what_was_accepted_before_the_end_comes_out)
{
    for (int round = 0; round < 50; round++) {
        work_queue<int> q(2); std::atomic<int> in = 0, out = 0;
        {
            std::vector<std::jthread> all;
            for (int i = 0; i < 3; i++) { all.emplace_back([&] { while (q.push(1)) in++; }); all.emplace_back([&] { while (q.pop()) out++; }); }
            usleep(200); q.close();
        }
        CHECK_EQ(out.load(), in.load());
    }
}
TEST(items_that_can_only_be_moved)
{
    work_queue<std::unique_ptr<std::string>> q(2); q.push(std::make_unique<std::string>("a.txt"));
    CHECK_EQ(*q.pop().value(), "a.txt");
}
