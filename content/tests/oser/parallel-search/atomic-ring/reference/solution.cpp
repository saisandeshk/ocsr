#include <atomic>
#include <cstddef>
#include <iostream>
#include <optional>
#include <thread>
#include <utility>
#include <vector>

/* A ring for one thread that writes and one that reads. The slots are ordinary memory: the two indexes say whose they
   are. Each index is changed by one thread only. */
template <class T>
class atomic_ring {
public:
    /* One slot always stays empty: the ring holds slots - 1 values. */
    explicit atomic_ring(std::size_t slots) : slot(slots) {}

    /* Only for the writer. False when the ring is full, and then the value has not been touched. */
    bool push(T &&value)
    {
        const std::size_t at = tail.load(std::memory_order_relaxed), next = (at + 1) % slot.size();
        // Acquire: the reader has finished with the slots that it has passed.
        if (next == head.load(std::memory_order_acquire))
            return false;
        slot[at].emplace(std::move(value));
        // Release: who sees the new tail sees the value too.
        tail.store(next, std::memory_order_release);
        return true;
    }

    /* Only for the reader. Nothing when the ring is empty. */
    std::optional<T> pop()
    {
        const std::size_t at = head.load(std::memory_order_relaxed);
        if (at == tail.load(std::memory_order_acquire))
            return {};
        std::optional<T> value = std::move(slot[at]);
        slot[at].reset();
        head.store((at + 1) % slot.size(), std::memory_order_release);
        return value;
    }

private:
    std::vector<std::optional<T>> slot;
    alignas(64) std::atomic<std::size_t> head = 0; // the next slot to read
    alignas(64) std::atomic<std::size_t> tail = 0; // the next slot to write
};

int main()
{
    atomic_ring<int> ring(2);
    std::jthread writer([&] {
        for (int i = 1; i <= 5;)
            if (ring.push(int(i)))
                i++;
            else
                std::this_thread::yield();
    });
    for (int seen = 0; seen < 5;)
        if (const auto x = ring.pop()) {
            std::cout << *x << '\n';
            seen++;
        } else {
            std::this_thread::yield();
        }
}
