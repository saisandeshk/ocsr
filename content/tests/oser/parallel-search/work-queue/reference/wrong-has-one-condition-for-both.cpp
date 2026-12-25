#include <condition_variable>
#include <cstddef>
#include <deque>
#include <iostream>
#include <mutex>
#include <optional>
#include <thread>
#include <utility>

/* A queue with a limited number of places, for many threads. Everything is protected by one mutex. There are two
   reasons to wait, so there are two conditions: who is woken is always one who can go on. */
template <class T>
class work_queue {
public:
    explicit work_queue(std::size_t capacity) : places(capacity) {}

    /* Waits while the queue is full. False when it is closed. */
    bool push(T item)
    {
        std::unique_lock hold(m);
        has_place.wait(hold, [&] { return closed || items.size() < places; });
        if (closed)
            return false;
        items.push_back(std::move(item));
        has_item.notify_one();
        return true;
    }

    /* Waits while the queue is empty. Nothing when it is closed and no item is left. */
    std::optional<T> pop()
    {
        std::unique_lock hold(m);
        has_item.wait(hold, [&] { return closed || !items.empty(); });
        if (items.empty())
            return {};
        std::optional<T> item = std::move(items.front());
        items.pop_front();
        has_place.notify_one();
        return item;
    }

    /* From now on nothing is accepted. Wakes everyone who waits. */
    void close()
    {
        const std::lock_guard hold(m);
        closed = true;
        has_item.notify_all();
        has_place.notify_all();
    }

private:
    std::mutex m;
    std::condition_variable has_item, &has_place = has_item;
    std::deque<T> items;
    const std::size_t places;
    bool closed = false;
};

int main()
{
    work_queue<int> tickets(1);
    std::jthread consumer([&] {
        while (auto t = tickets.pop())
            std::cout << "ticket " << *t << '\n';
    });
    for (int i = 1; i <= 5; i++)
        tickets.push(i);
    tickets.close();
}
