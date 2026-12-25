The tests use this class. It is the beginning of an event loop: whoever watches a descriptor leaves a function that is called when there is something to read.

```cpp
enum class Trigger { Level, Edge };

class Watcher {
public:
    explicit Watcher(Trigger trigger);

    /* From now on, ready is called when something can be read from fd. */
    void add(int fd, std::function<void()> ready);

    /* From now on, nothing is called for fd. */
    void remove(int fd);

    /* Waits until there is something to report, but no longer than this.
       Calls the functions, and returns how many it has called. */
    int wait(int milliseconds);
};
```

- With `Trigger::Level`, every `wait` reports a pipe as long as there are bytes left in it. With `Trigger::Edge`, a pipe is reported again only after new bytes have come.
- The end counts as something to read: a pipe whose writer is closed is reported too.
- One call of `wait` may report only a part of what is ready. The next calls bring the rest.
- A function may call `add` and `remove`, for its own descriptor and for others. After `remove` returns, the function for that descriptor is not called any more, whatever `wait` has already heard from the kernel. This holds also when the descriptor is closed at once and its number comes back with a new pipe.
- `remove` is called before the descriptor is closed.
- When the kernel cannot watch a descriptor, as with an ordinary file, `add` throws `std::system_error`, and nothing has changed.
- A `Watcher` that goes away leaves no descriptor open. It does not close those it was given.

The tests give you the read ends of pipes that do not block. The comparison with `poll` belongs into your `main` and is not tested, and neither is your sketch for `io_uring`.
