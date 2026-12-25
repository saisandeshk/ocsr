The tests use this class from several threads at the same time. What it keeps in private is up to you.

```cpp
template <class T>
class work_queue {
public:
    explicit work_queue(std::size_t capacity); /* at least 1 */

    /* Waits while the queue is full. False when it is closed: then the item
       was not accepted. */
    bool push(T item);

    /* Waits while the queue is empty. Nothing when it is closed and no
       accepted item is left. */
    std::optional<T> pop();

    /* From now on nothing is accepted. Wakes everyone who waits. */
    void close();
};
```

- The item that was accepted first comes out first.
- An item that was accepted before `close` still comes out, once. A `push` that waits when the queue is closed returns `false`.
- Who waits, sleeps. A thread may wake up without a reason, and goes on waiting then.
- Closing a second time changes nothing. A queue is destroyed only when no thread uses it any more.

The tests also build this file with ThreadSanitizer, where it is available, and expect no report. What `main` does is up to you.
