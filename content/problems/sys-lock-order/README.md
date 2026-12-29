---
name: sys-lock-order
title: A deadlock that has not happened yet (lock order)
tags: [concurrency, deadlock, graphs]
difficulty: Advanced
---

## Statement

One thread takes lock A and then B, another one takes B and then A. If both have their first lock at the same moment, both wait forever. In a test this never happens, because the moment is short. But the test has seen both orders, and that is enough to know. You write the tool that looks at a run in which nothing went wrong, and says which deadlocks were possible.

The run is a list `trace` of `(thread, action, lock)` in the order in which it happened, where `action` is `"lock"` or `"unlock"`.

Write two functions.

- `edges(trace)` returns a dictionary. For each pair `(a, b)` such that a thread took `b` while it held `a`, it has a set of pairs `(thread, held)`: which thread did it, and the `frozenset` of all locks that it held at that moment, without `b`.
- `deadlocks(trace)` returns all possible deadlocks. Each is a tuple of at least two different locks $(l_1, \dots, l_n)$ for which there are $n$ different threads, where thread $i$ took $l_{i+1}$ while it held $l_i$, and the last one took $l_1$ while it held $l_n$. In addition, no lock may be in the `held` of two of them.

### Example

Two transfers between accounts, one after the other, without any problem. In the second trace both threads take a third lock before. Then the philosophers: five threads, five forks, and each takes the left one first.

```python
def take(thread, *locks):
    return [(thread, what, x) for what in ("lock", "unlock") for x in locks]

print(edges(take(1, "a", "b")))
print(deadlocks(take(1, "a", "b") + take(2, "b", "a")))
print(deadlocks(take(1, "gate", "a", "b") + take(2, "gate", "b", "a")))

left_first = [take(i, i, (i + 1) % 5) for i in range(5)]
print(deadlocks(sum(left_first, [])))
print(deadlocks(sum(left_first[:4], []) + take(4, 0, 4)))
```

```text output
{('a', 'b'): {(1, frozenset({'a'}))}}
[('a', 'b')]
[]
[(0, 1, 2, 3, 4)]
[]
```

### Rules

- A thread can hold any number of locks, and it can give them back in any order. It never takes a lock that it holds already, and it gives back only what it holds. At the end some locks may still be held.
- The same deadlock is reported once, however often it was seen. Its tuple starts with the smallest of its locks, and the result is a sorted list of tuples. All locks in a trace can be compared with each other.
- $n$ different threads: a thread cannot wait for itself. So a single thread that takes A, B and later B, A is no deadlock.
- Two threads that hold the same lock cannot be at these places at the same moment, since only one can have it. This is what the condition on `held` says.
- If a pair `(a, b)` was seen several times with different threads or `held`, one good choice is enough.
- There are at most ten locks. The trace is not changed.

### Hints

<details>
<summary>Hint 1: one pass over the trace</summary>

For each thread, keep the set of the locks that it holds. What do you write down when it takes another one?

</details>

<details>
<summary>Hint 2: a circle in a graph</summary>

The locks are the points and the pairs are the arrows. You look for circles that visit no point twice. If you start each circle at its smallest lock and never go to a smaller one, you find each circle once.

</details>

<details>
<summary>Hint 3: check while you walk</summary>

Extend a path by one arrow at a time, together with one of its pairs `(thread, held)`. Give up at once if the thread was used already, or if `held` has a lock in common with what was collected so far.

</details>

## Theory

### Four conditions

For a deadlock four things have to come together: a lock belongs to one thread at a time, a thread keeps what it has while it waits, nobody can take a lock away, and there is a circle of threads in which each waits for the next. Remove one of them and there is no deadlock. The first three are part of how locks work. So one removes the circle.

If all locks have an order, and each thread takes them only in this order, no circle can arise. Think of the thread that holds the largest lock of all that are held. It can wait only for a larger one, and nobody holds such a lock. So it goes on.

## Explanation

The tool learns from runs that went well. A deadlock needs two threads at the wrong moment, but the arrows of the graph appear whenever the code is run at all, by one thread after the other. So one test that reaches each place once is enough, and no luck is needed.

The two conditions keep the tool quiet where it should be. Without "different threads" it reports a thread that changes its mind about the order, and without the condition on `held` it reports code that is protected by a lock around it. A tool that cries wolf is switched off.

It can still be wrong in both directions. It misses what the run did not reach. And it reports circles that cannot happen for a reason that it does not see, for example because one thread starts only after the other has ended.

The last line of the example is the classic repair. Four philosophers take the left fork first and one takes the right one first, which means that all of them take the fork with the smaller number first. For a transfer between two accounts the same trick works: lock the account with the smaller number first, whichever direction the money goes.

The Linux kernel has a checker of this kind built in, and thread checkers for C and C++ report "lock order inversion" with the same idea.

## Afterwards

<details>
<summary>How can a tool find a deadlock in a run that did not have one?</summary>

It notes which lock was taken while which others were held. A circle in these pairs, by different threads, can become a deadlock with another timing.

</details>

<details>
<summary>Why does a fixed order of all locks prevent deadlocks?</summary>

The thread that holds the largest lock of all can only wait for a larger one, which nobody holds. So there is always one that goes on, and no circle.

</details>

<details>
<summary>When is a circle in the lock order harmless?</summary>

If all threads in it hold a common lock at that moment, or if it is made by one thread alone. Then the threads cannot be at these places together.

</details>
