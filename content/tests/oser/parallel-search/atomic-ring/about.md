Three files stand side by side: this one with the ring in C++, and `ring.c` with `ring.h` for the ring of integers in C. One thread pushes and one other thread pops. The tests use this class:

```cpp
template <class T>
class atomic_ring {
public:
    /* One slot always stays empty: the ring holds slots - 1 values. */
    explicit atomic_ring(std::size_t slots); /* at least 2 */

    /* Only for the writer. False when the ring is full, and then the value
       has not been touched. */
    bool push(T &&value);

    /* Only for the reader. Nothing when the ring is empty. */
    std::optional<T> pop();
};
```

And this is all of `ring.h`:

```c
struct ring;
struct ring *ring_new(size_t slots);  /* NULL when there is no memory */
bool ring_push(struct ring *r, int value);
bool ring_pop(struct ring *r, int *value);
void ring_free(struct ring *r);
```

- Neither function waits for the other thread, and there is no lock.
- The values that are left are destroyed with the ring.

The tests build both rings with ThreadSanitizer as well, where it is available, and expect no report. Only there one sees whether a slot is really handed over: on many processors a wrong memory order goes well almost always. The measurements, and what `main` does, are for you.
