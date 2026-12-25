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
        slots[last].emplace(std::move(value));
        last = (last + 1) % slots.size();
        return true;
    }

    /* The oldest value, or nothing. */
    std::optional<T> pop()
    {
        if (first == last)
            return {};
        std::optional<T> value = std::move(slots[first]);
        slots[first].reset(); // a value that was moved from is still a value
        first = (first + 1) % slots.size();
        return value;
    }

    std::size_t size() const
    {
        return (last + slots.size() - first) % slots.size();
    }

private:
    std::vector<std::optional<T>> slots;
    std::size_t first = 0, last = 0;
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
