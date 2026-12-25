The table takes the type of its lock as a parameter, so that the same requests can run with both. The tests use this:

```cpp
struct entry { long count, version; };

template <class Mutex>
class match_table {
public:
    /* A copy of the entry with this name, or nothing. */
    std::optional<entry> find(std::string_view name) const;

    /* Replaces the count. The version of a new name is 1, and every further
       set makes it one higher. */
    void set(std::string_view name, long count);
};
```

- `Mutex` is `std::mutex`, `std::shared_mutex`, or a type of the tests with the same member functions. It is made without arguments.
- With a lock that has `lock_shared`, `find` holds it shared: several can read at the same time. `set` always holds it for itself alone.
- A reader never sees a new count with an old version, nor the other way round.
- When a function has returned, the lock is free.

The tests also build this file with ThreadSanitizer, where it is available, and expect no report. The measurements, and what `main` does, are for you.
