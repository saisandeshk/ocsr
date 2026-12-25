#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"
#include <memory>
#include <string>

/* What comes out next, as text. */
static std::string next(circular_queue<std::string> &q) { auto x = q.pop(); return x ? *x : "nothing"; }
/* A value that is counted, cannot be copied and cannot be made without a number. */
struct counted {
    static inline int alive = 0; int number;
    explicit counted(int n) : number(n) { alive++; }
    counted(counted &&o) noexcept : number(o.number) { o.number = 0; alive++; }
    counted &operator=(counted &&o) noexcept { number = o.number; if (this != &o) o.number = 0; return *this; }
    ~counted() { alive--; }
};

TEST(values_come_out_in_the_order_they_went_in)
{
    circular_queue<std::string> q(3);
    CHECK(q.push("A")); CHECK(q.push("B")); CHECK(q.push("C"));
    CHECK_EQ(next(q), "A"); CHECK_EQ(next(q), "B"); CHECK_EQ(next(q), "C");
}
TEST(it_goes_on_at_the_first_slot)
{
    circular_queue<std::string> q(3); q.push("A"); q.push("B"); q.push("C");
    CHECK_EQ(next(q), "A");
    CHECK(q.push("D"));
    CHECK_EQ(next(q), "B"); CHECK_EQ(next(q), "C"); CHECK_EQ(next(q), "D");
    CHECK_EQ(next(q), "nothing");
}
TEST(an_empty_queue_gives_nothing)
{
    circular_queue<std::string> q(3);
    CHECK_EQ(next(q), "nothing");
    q.push("A"); next(q);
    CHECK_EQ(next(q), "nothing");
    CHECK(q.push("B")); CHECK_EQ(next(q), "B");
}
TEST(a_full_queue_refuses_and_stays_as_it_is)
{
    circular_queue<std::string> q(3); q.push("A"); q.push("B"); q.push("C");
    CHECK(!q.push("D")); CHECK(!q.push("E"));
    CHECK_EQ(q.size(), 3);
    CHECK_EQ(next(q), "A"); CHECK_EQ(next(q), "B"); CHECK_EQ(next(q), "C"); CHECK_EQ(next(q), "nothing");
}
TEST(the_size_goes_from_empty_to_full)
{
    circular_queue<int> q(3);
    for (int round = 0; round < 5; round++) {
        CHECK_EQ(q.size(), 0);
        for (int i = 1; i <= 3; i++) { CHECK(q.push(int(i))); CHECK_EQ(q.size(), i); }
        for (int i = 2; i >= 0; i--) { CHECK(q.pop().has_value()); CHECK_EQ(q.size(), i); }
        q.push(7); q.pop(); /* so that the next round begins at another slot */
    }
}
TEST(one_slot_is_enough_for_a_queue)
{
    circular_queue<int> q(1);
    for (int i = 0; i < 10; i++) { CHECK(q.push(int(i))); CHECK(!q.push(99)); CHECK_EQ(q.pop().value(), i); CHECK(!q.pop()); }
}
TEST(a_long_run_through_few_slots)
{
    circular_queue<int> q(3); int in = 0, out = 0;
    for (int i = 0; i < 10000; i++) {
        if (i * 7 % 5 < 3) { if (q.push(int(in))) in++; } else if (auto x = q.pop()) CHECK_EQ(*x, out++);
        CHECK_EQ(q.size(), in - out);
    }
}
TEST(values_that_can_only_be_moved)
{
    circular_queue<std::unique_ptr<int>> q(2); auto a = std::make_unique<int>(5); int *at = a.get();
    CHECK(q.push(std::move(a)));
    CHECK(a == nullptr);
    CHECK(q.pop().value().get() == at);
}
TEST(a_value_that_is_refused_stays_with_the_caller)
{
    circular_queue<std::unique_ptr<int>> q(1); q.push(std::make_unique<int>(1)); auto b = std::make_unique<int>(2);
    CHECK(!q.push(std::move(b)));
    CHECK(b != nullptr);
    CHECK_EQ(*b, 2);
}
TEST(an_empty_slot_holds_no_value)
{
    circular_queue<counted> q(3);
    CHECK_EQ(counted::alive, 0);
    q.push(counted(1)); q.push(counted(2));
    CHECK_EQ(counted::alive, 2);
    { auto x = q.pop(); CHECK_EQ(x->number, 1); CHECK_EQ(counted::alive, 2); }
    CHECK_EQ(counted::alive, 1);
}
TEST(what_is_left_goes_with_the_queue)
{
    long before = heap.held;
    {
        circular_queue<counted> q(3); for (int i = 1; i <= 3; i++) q.push(counted(i));
        q.pop(); q.push(counted(4)); q.pop();
        CHECK_EQ(counted::alive, 2);
    }
    CHECK_EQ(counted::alive, 0);
    { circular_queue<std::string> q(3); q.push(std::string(100, 'x')); q.push(std::string(100, 'y')); q.pop(); }
    CHECK_EQ(heap.held, before);
}
TEST(pushing_takes_no_memory_for_slots)
{
    circular_queue<int> q(1000); long taken = heap.taken;
    for (int i = 0; i < 3000; i++) { q.push(int(i)); if (i % 3 == 0) q.pop(); }
    CHECK_EQ(heap.taken, taken);
}
