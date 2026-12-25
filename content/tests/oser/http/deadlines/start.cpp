#include <chrono>
#include <cstdint>
#include <optional>
#include <string>
#include <vector>

using Tick = std::int64_t;

class Deadlines {
public:
    /* This id is due at that tick. If it has a deadline already, the new one takes its place. */
    void set(const std::string &id, Tick tick)
    {
        (void)id, (void)tick;
    }

    /* This id has no deadline any more. It is fine if it never had one. */
    void cancel(const std::string &id)
    {
        (void)id;
    }

    /* Takes out all ids whose tick is now or was before, the earliest first. */
    std::vector<std::string> due(Tick now)
    {
        (void)now;
        return {"nobody"};
    }

    /* The earliest tick of all, or nothing when there is no deadline. */
    std::optional<Tick> next()
    {
        return {};
    }
};

class Timer {
public:
    using Moment = std::chrono::steady_clock::time_point;

    int descriptor() const
    {
        return -1;
    }

    /* The descriptor becomes readable at this moment, at once if it is over, or never without one. */
    void set(std::optional<Moment> when)
    {
        (void)when;
    }
};

int main()
{
    // Set A for 5 and B for 7, move A to 9, and print who is due. Do it with a Timer then.
}
