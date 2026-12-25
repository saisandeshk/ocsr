The tests use this class. They are the event loop, and all calls come from their one thread.

```cpp
struct Result {
    int number;
    std::string text;
};

class Jobs {
public:
    /* Starts two workers. At most `most` jobs are in hand at a time. */
    explicit Jobs(std::size_t most);

    /* An eventfd, readable as soon as deliver() has something to give. */
    int descriptor() const;

    /* Gives a job to the workers. False when `most` are in hand already:
       then nothing has changed. */
    bool submit(int number, std::function<std::string()> work);

    /* This job is not delivered any more. */
    void cancel(int number);

    /* All results whose turn it is, in the order of the submits. */
    std::vector<Result> deliver();
};
```

- The turn of a job comes when every job that was submitted before it is delivered or cancelled. The numbers say nothing about the order.
- A job is in hand from `submit` until it is delivered or cancelled. Then its number can be used again, for another job, even while the work of the old one still runs. The old result never comes out, neither before the new one nor in its place.
- No call waits for a worker, only the destructor does. It lets the work that has begun come to its end, and begins no other.
- Work that is cancelled before it has begun is never called. All other work is called once.
- When a `cancel` makes it the turn of a job that is done already, the descriptor becomes readable too.
- The descriptor may be readable although no job has its turn. But after `deliver` it is quiet until another job is done, or one is cancelled.
- A worker with nothing to do sleeps.

`cancel` is called only for jobs in hand, and work throws nothing. The version with `std::shared_ptr` and `std::weak_ptr` is for you to compare.
