#include <atomic>
#include <functional>
#include <iostream>
#include <mutex>
#include <thread>
#include <vector>

/* Runs this in so many threads at the same time, and waits until all have ended. Each gets its number. */
static void in_threads(int threads, const std::function<void(int)> &work)
{
    std::vector<std::jthread> all; // joined when it goes
    for (int i = 0; i < threads; i++)
        all.emplace_back(work, i);
}

/* One counter that a mutex protects. */
long count_locked(int threads, long events)
{
    long total = 0;
    std::mutex m;
    in_threads(threads, [&](int) {
        for (long i = 0; i < events; i++) {
            const std::lock_guard hold(m);
            total++;
        }
    });
    return total;
}

/* One atomic counter. */
long count_atomic(int threads, long events)
{
    static std::atomic<long> total = 0;
    in_threads(threads, [&](int) {
        // Relaxed is enough: the count publishes nothing else, and it is read after all threads were joined.
        for (long i = 0; i < events; i++)
            total.fetch_add(1, std::memory_order_relaxed);
    });
    return total;
}

/* A counter for each thread, added up at the end. */
long count_separate(int threads, long events)
{
    struct alignas(64) counter { // each on a cache line of its own
        long n = 0;
    };
    std::vector<counter> counters(static_cast<std::size_t>(threads));
    in_threads(threads, [&](int me) {
        for (long i = 0; i < events; i++)
            counters[static_cast<std::size_t>(me)].n++;
    });
    long total = 0;
    for (const counter &c : counters)
        total += c.n;
    return total;
}

int main()
{
    for (auto count : { count_locked, count_atomic, count_separate })
        std::cout << count(4, 1000) << '\n';
}
