The tests use two classes. The first one keeps the deadlines, and has no clock: a tick is a number, and the caller says which one it is now.

```cpp
using Tick = std::int64_t;

class Deadlines {
public:
    /* This id is due at that tick. If it has a deadline already,
       the new one takes its place. */
    void set(const std::string &id, Tick tick);

    /* This id has no deadline any more. It is fine if it never had one. */
    void cancel(const std::string &id);

    /* Takes out all ids whose tick is now or was before, the earliest first.
       With the same tick, the one that was set first comes first. */
    std::vector<std::string> due(Tick now);

    /* The earliest tick of all, or nothing when there is no deadline. */
    std::optional<Tick> next();
};
```

The second one is the `timerfd`:

```cpp
class Timer {
public:
    using Moment = std::chrono::steady_clock::time_point;

    int descriptor() const;

    /* The descriptor becomes readable at this moment, at once if it is over
       already, or never without one. What was set before does not count any
       more, and a descriptor that was readable for it is quiet again. */
    void set(std::optional<Moment> when);
};
```

- An id that was reported or cancelled can be set again. It has the new deadline then and no other.
- The space depends on how many ids have a deadline now. An id that is moved a million times needs no room for a million entries.
- A hundred thousand deadlines are no reason to become slow.
- A `Timer` that goes away leaves nothing open.
