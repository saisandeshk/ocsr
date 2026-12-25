#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <atomic>
#include <dlfcn.h>
#include <pthread.h>

/* Every new thread waits at a gate until as many as expected are there. Who starts them one after the other never gets them together. */
static std::atomic<int> started, ended; static int expected; static std::atomic<bool> alone;
struct job { void *(*run)(void *); void *with; };
static void *gate(void *p)
{
    job j = *static_cast<job *>(p); delete static_cast<job *>(p);
    for (int i = 0; started < expected && !alone; i++) { if (i > 300) alone = true; usleep(1000); }
    void *r = j.run(j.with); ended++; return r;
}
extern "C" int pthread_create(pthread_t *t, const pthread_attr_t *a, void *(*run)(void *), void *with) noexcept
{
    static auto real = reinterpret_cast<int (*)(pthread_t *, const pthread_attr_t *, void *(*)(void *), void *)>(dlsym(RTLD_NEXT, "pthread_create"));
    started++; return real(t, a, gate, new job{ run, with });
}
static long with(long (*count)(int, long), int threads, long events) { started = ended = 0; alone = false; expected = threads; return count(threads, events); }

TEST(four_threads_with_a_thousand_events_each)
{
    CHECK_EQ(with(count_locked, 4, 1000), 4000);
    CHECK_EQ(with(count_atomic, 4, 1000), 4000);
    CHECK_EQ(with(count_separate, 4, 1000), 4000);
}
TEST(every_call_begins_at_0)
{
    for (auto count : { count_locked, count_atomic, count_separate }) {
        CHECK_EQ(with(count, 2, 10), 20);
        CHECK_EQ(with(count, 3, 10), 30);
        CHECK_EQ(with(count, 1, 0), 0);
    }
}
TEST(each_starts_as_many_threads_as_it_is_told)
{
    for (auto count : { count_locked, count_atomic, count_separate }) { with(count, 3, 5); CHECK_EQ(started.load(), 3); }
}
TEST(the_threads_run_at_the_same_time)
{
    for (auto count : { count_locked, count_atomic, count_separate }) { CHECK_EQ(with(count, 4, 100), 400); CHECK(!alone); }
}
TEST(all_threads_have_ended_when_the_total_is_there)
{
    for (auto count : { count_locked, count_atomic, count_separate }) { with(count, 4, 100000); CHECK_EQ(ended.load(), started.load()); }
}
TEST(no_event_is_lost_with_a_mutex)
{
    CHECK_EQ(with(count_locked, 4, 200000), 800000);
}
TEST(no_event_is_lost_with_an_atomic_counter)
{
    for (int i = 0; i < 5; i++) CHECK_EQ(with(count_atomic, 4, 200000), 800000);
}
TEST(no_event_is_lost_with_separate_counters)
{
    CHECK_EQ(with(count_separate, 8, 200000), 1600000);
}
