#include <atomic>
#include <cstddef>
#include <optional>
#include <vector>

/* A ring for one thread that writes and one that reads. */
template <class T>
class atomic_ring {
public:
    /* One slot always stays empty: the ring holds slots - 1 values. */
    explicit atomic_ring(std::size_t slots)
    {
        (void)slots;
    }

    /* Only for the writer. False when the ring is full, and then the value has not been touched. */
    bool push(T &&value)
    {
        (void)value;
        return false;
    }

    /* Only for the reader. Nothing when the ring is empty. */
    std::optional<T> pop()
    {
        return {};
    }
};

int main()
{
}
