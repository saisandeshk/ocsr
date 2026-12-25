#include <condition_variable>
#include <cstddef>
#include <mutex>
#include <optional>
#include <queue>

/* A queue with a limited number of places, for many threads. */
template <class T>
class work_queue {
public:
    explicit work_queue(std::size_t capacity)
    {
        (void)capacity;
    }

    /* Waits while the queue is full. False when it is closed. */
    bool push(T item)
    {
        (void)item;
        return false;
    }

    /* Waits while the queue is empty. Nothing when it is closed and no item is left. */
    std::optional<T> pop()
    {
        return {};
    }

    /* From now on nothing is accepted. Wakes everyone who waits. */
    void close() {}
};

int main()
{
}
