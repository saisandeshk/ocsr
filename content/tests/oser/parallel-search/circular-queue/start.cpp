#include <cstddef>
#include <optional>
#include <vector>

/* A queue with a fixed number of slots, which are used again and again. */
template <class T>
class circular_queue {
public:
    explicit circular_queue(std::size_t capacity)
    {
        (void)capacity;
    }

    /* False when the queue is full, and then the value has not been touched. */
    bool push(T &&value)
    {
        (void)value;
        return false;
    }

    /* The oldest value, or nothing. */
    std::optional<T> pop()
    {
        return {};
    }

    std::size_t size() const
    {
        return 0;
    }
};

int main()
{
}
