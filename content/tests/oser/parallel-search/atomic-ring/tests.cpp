#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"
#include <memory>
#include <string>
#include <thread>

static int next(atomic_ring<int> &r) { return r.pop().value_or(-1); }
struct counted {
    static inline int alive = 0; int number;
    explicit counted(int n) : number(n) { alive++; }
    counted(counted &&o) noexcept : number(o.number) { alive++; }
    counted &operator=(counted &&) = default;
    ~counted() { alive--; }
};

TEST(values_come_out_in_the_order_they_went_in)
{
    atomic_ring<int> r(4);
    CHECK_EQ(next(r), -1);
    CHECK(r.push(1)); CHECK(r.push(2)); CHECK(r.push(3));
    CHECK_EQ(next(r), 1); CHECK_EQ(next(r), 2); CHECK_EQ(next(r), 3); CHECK_EQ(next(r), -1);
}
TEST(one_slot_stays_empty)
{
    atomic_ring<int> r(4);
    CHECK(r.push(1)); CHECK(r.push(2)); CHECK(r.push(3)); CHECK(!r.push(4));
    CHECK_EQ(next(r), 1);
    CHECK(r.push(5)); CHECK(!r.push(6));
    CHECK_EQ(next(r), 2); CHECK_EQ(next(r), 3); CHECK_EQ(next(r), 5); CHECK_EQ(next(r), -1);
}
TEST(two_slots_hold_one_value)
{
    atomic_ring<int> r(2);
    for (int i = 0; i < 100; i++) { CHECK(r.push(int(i))); CHECK(!r.push(999)); CHECK_EQ(next(r), i); CHECK_EQ(next(r), -1); }
}
TEST(a_value_that_is_refused_stays_with_the_writer)
{
    atomic_ring<std::unique_ptr<int>> r(2); auto a = std::make_unique<int>(1), b = std::make_unique<int>(2);
    CHECK(r.push(std::move(a))); CHECK(!r.push(std::move(b)));
    CHECK(b != nullptr);
    CHECK_EQ(*r.pop().value(), 1);
    CHECK(r.push(std::move(b))); CHECK_EQ(*r.pop().value(), 2);
}
TEST(a_slot_that_was_read_holds_no_value)
{
    long before = heap.held;
    {
        atomic_ring<counted> r(4); r.push(counted(1)); r.push(counted(2)); CHECK_EQ(counted::alive, 2);
        { auto x = r.pop(); CHECK_EQ(x->number, 1); }
        CHECK_EQ(counted::alive, 1);
    }
    CHECK_EQ(counted::alive, 0);
    CHECK_EQ(heap.held, before);
}
/* Numbers from one thread to another. The first that is not the next one is returned, or -1. */
static int first_gap(std::size_t slots, int count, bool slow_reader)
{
    atomic_ring<int> r(slots); int gap = -1;
    std::jthread writer([&] { for (int i = 0; i < count;) if (r.push(int(i))) i++; else std::this_thread::yield(); });
    if (slow_reader) usleep(20000);
    for (int i = 0; i < count;) if (auto x = r.pop()) { if (*x != i && gap < 0) gap = i; i++; } else std::this_thread::yield();
    return gap;
}
TEST(numbers_stay_consecutive_between_two_threads)
{
    CHECK_EQ(first_gap(8, 50000, false), -1);
}
TEST(a_reader_that_pauses_finds_everything)
{
    CHECK_EQ(first_gap(8, 5000, true), -1);
}
TEST(two_slots_are_enough_for_two_threads)
{
    CHECK_EQ(first_gap(2, 20000, false), -1);
}
