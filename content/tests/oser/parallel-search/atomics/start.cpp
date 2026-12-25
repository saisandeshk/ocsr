#include <atomic>
#include <iostream>
#include <mutex>
#include <thread>
#include <vector>

/* Each of these starts so many threads, records so many events in every one, and returns the total. */

/* One counter that a mutex protects. */
long count_locked(int threads, long events)
{
    (void)threads, (void)events;
    return 0;
}

/* One atomic counter. */
long count_atomic(int threads, long events)
{
    (void)threads, (void)events;
    return 0;
}

/* A counter for each thread, added up at the end. */
long count_separate(int threads, long events)
{
    (void)threads, (void)events;
    return 0;
}

int main()
{
    for (auto count : { count_locked, count_atomic, count_separate })
        std::cout << count(4, 1000) << '\n';
}
