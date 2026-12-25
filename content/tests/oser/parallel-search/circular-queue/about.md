The tests use this class with numbers, strings and types of their own. What it keeps in private is up to you.

```cpp
template <class T>
class circular_queue {
public:
    explicit circular_queue(std::size_t capacity); /* at least 1 */

    /* Moves the value into the queue. False when the queue is full, and then
       the value has not been touched. */
    bool push(T &&value);

    /* Moves the oldest value out. Nothing when the queue is empty. */
    std::optional<T> pop();

    std::size_t size() const;
};
```

- T can be a type that can only be moved, and one that cannot be made without arguments.
- The value that is popped does not live on in the queue. The values that are left are destroyed with the queue, each once.
- The slots have their place from the beginning: no push needs new memory for them.

Copies of a queue, and more than one thread, are not tested. Neither is what `main` does.
