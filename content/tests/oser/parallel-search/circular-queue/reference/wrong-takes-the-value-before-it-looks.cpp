#include <cstddef>
#include <iostream>
#include <optional>
#include <string>
#include <utility>
#include <vector>

/* A queue with a fixed number of slots, which are used again and again. A slot holds a value or nothing, so T does not
   need a value that stands for "empty". */
template <class T>
class circular_queue {
public:
    explicit circular_queue(std::size_t capacity) : slots(capacity) {}

    /* False when the queue is full, and then the value has not been touched. */
    bool push(T &&value)
    {
        std::optional<T> taken = std::move(value);
        if (count == slots.size())
            return false;
        slots[(first + count) % slots.size()] = std::move(taken);
        count++;
        return true;
    }

    /* The oldest value, or nothing. */
    std::optional<T> pop()
    {
        if (count == 0)
            return {};
        std::optional<T> value = std::move(slots[first]);
        slots[first].reset(); // a value that was moved from is still a value
        first = (first + 1) % slots.size();
        count--;
        return value;
    }

    std::size_t size() const
    {
        return count;
    }

private:
    std::vector<std::optional<T>> slots;
    std::size_t first = 0, count = 0; // with the count, a full queue and an empty one look different
};

int main()
{
    circular_queue<std::string> q(3);
    for (const char *name : { "A", "B", "C" })
        q.push(name);
    q.pop();
    q.push("D");
    while (auto name = q.pop())
        std::cout << *name << '\n';
}
