---
name: sys-fair-rwlock
title: Many readers or one writer, and nobody waits forever
tags: [concurrency, locks, simulation]
difficulty: Intermediate
---

## Statement

Many threads read the same table, and now and then one changes it. Readers do not disturb each other, so any number of them may be inside at the same time. A writer has to be alone. The first solution that comes to mind lets readers in whenever no writer is inside. It works, and in a busy hour the writer never gets its turn.

You write the part that decides, without threads: a lock that is told who arrives and who leaves, and that says who may enter. Then you measure how long everybody waits.

`Lock(policy)` has two methods, and both return the list of the numbers that enter now.

- `arrive(who, kind)`: thread `who` wants to enter, and `kind` is `"read"` or `"write"`.
- `leave(who)`: thread `who`, which was inside, goes out.

There are two policies.

- `"readers"`: a reader enters if no writer is inside. When a writer leaves, all waiting readers enter. Only if there are none, and nobody is inside, the writer that has waited longest enters.
- `"fair"`: nobody overtakes. Whoever arrives goes to the end of the line. The first in the line enters as soon as possible, and then the next one is looked at.

Then write `waits(requests, policy)`. A request is `(time, kind, duration)`: thread `i` arrives at `requests[i][0]` and stays inside for `duration`. It returns a list with the time that each one had to wait.

### Example

Every 6 ms a reader comes and stays for 10 ms, so there is always one inside. One writer comes at 15.

```python
requests = [(6 * i, "read", 10) for i in range(1000)]
requests.append((15, "write", 5))
for policy in ("readers", "fair"):
    times = waits(requests, policy)
    print(policy, "writer:", times[-1], "slowest reader:", max(times[:-1]))
```

```text output
readers writer: 5989 slowest reader: 0
fair writer: 7 slowest reader: 9
```

### Rules

- With `"fair"`, a reader enters if it is first in the line and no writer is inside, and a writer if it is first and nobody is inside. So a reader that arrives behind a waiting writer waits, even if only readers are inside.
- The lists that `arrive` and `leave` return are in the order in which the threads had arrived. They are empty if nobody enters.
- `who` can be any number. A thread that has left can come again.
- In `waits` all times are integers and all durations are at least 1. If several things happen at the same time, threads leave first, the one with the smallest number first. Then threads arrive, the smallest number first. `requests` need not be sorted.

### Hints

<details>
<summary>Hint 1: one line, two ways to look at it</summary>

Keep everybody who waits in one list, in the order of arrival. After each change, ask the same question again and again: who of them may enter now? The two policies differ only in their answer.

</details>

<details>
<summary>Hint 2: what has to be known about the inside?</summary>

How many readers there are, and whether there is a writer. How does `leave` know what the thread was?

</details>

<details>
<summary>Hint 3: a clock that jumps</summary>

A heap of events gives the next thing that happens. When a thread enters at a time, you know when it will leave, so you can put this event into the heap at once.

</details>

## Explanation

With `"readers"` the lock is free for a writer only at a moment at which no reader is inside. If readers come more often than they need to leave, there is no such moment, and the writer waits until the last reader has gone. That is *starvation*: nothing is broken, all others make progress, and one thread does not.

With `"fair"` the waiting writer closes the door behind the readers that are already inside. They finish, it enters, and then the readers behind it enter all at once. Each reader pays a little, and nobody waits without a bound.

The price is that fewer readers are inside at the same time: the door is closed although reading would be possible. And there is a trap. A thread that reads, and asks to read a second time while it is still inside, waits behind the writer, which waits for this thread. That is a deadlock which the first policy does not have.

Real locks let you choose or stand between the two. The one of `pthread` on Linux prefers readers by default. The one in the Linux kernel for memory maps, and those of Go and Java, keep writers from starving. A third policy, writers first, only turns the problem around.

The lock was written here without a single thread. Whoever separates the decision from the waiting can test the decision with plain lists.

## Afterwards

<details>
<summary>What is starvation, and how does it differ from a deadlock?</summary>

One thread waits without a bound while others go on. In a deadlock none of the threads involved can go on.

</details>

<details>
<summary>Why does a writer starve if readers may always join other readers?</summary>

It can enter only when no reader is inside. If a new reader always enters before the last one has left, this moment never comes.

</details>

<details>
<summary>What does a fair lock for readers and writers cost?</summary>

Readers have to wait although only readers are inside, as soon as a writer waits. And a thread that takes the read lock twice can block itself.

</details>
