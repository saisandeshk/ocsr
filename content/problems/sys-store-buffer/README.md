---
name: sys-store-buffer
title: Both threads read 0 (store buffers and fences)
tags: [concurrency, memory model, search]
difficulty: Advanced
---

## Statement

Two variables are 0. Thread 0 sets `x = 1` and then reads `y`. Thread 1 sets `y = 1` and then reads `x`. In every order of these four steps, at least one thread reads 1. On your laptop both can read 0. Processors do not wait until a store has reached the memory. They put it into a small queue, the *store buffer*, and go on. You write a tool that finds everything a program can see on such a machine, and then one that repairs the program.

A thread is a list of steps:

| step | what happens |
| --- | --- |
| `("store", name, value)` | the pair goes to the end of the thread's own buffer |
| `("load", name)` | the thread reads the newest value for `name` in its own buffer. If there is none, it reads the memory |
| `("fence",)` | can be done only when the thread's own buffer is empty |

Besides, at any time the oldest entry of any buffer can move to the memory. All variables are 0 at the beginning.

Write two functions.

- `outcomes(threads, buffers=True)` returns the set of all possible results. A result is a tuple with the values of all loads, those of thread 0 first, in the order in which they stand in the program. With `buffers=False` there are no buffers: each store goes to the memory at once.
- `repair(threads)` finds the smallest number of fences after which the program can see only what it could see without buffers. It returns a sorted list of places `(thread, k)`: a fence before step `k` of this thread.

### Example

First the program from above. In the second one, a thread writes data and then sets a flag, and the other one reads the flag and then the data. This works on x86-64 without a fence.

```python
crossed = [
    [("store", "x", 1), ("load", "y")],
    [("store", "y", 1), ("load", "x")],
]
print(sorted(outcomes(crossed, buffers=False)))
print(sorted(outcomes(crossed)))
print(repair(crossed))

message = [
    [("store", "data", 7), ("store", "ready", 1)],
    [("load", "ready"), ("load", "data")],
]
print(sorted(outcomes(message)), repair(message))
```

```text output
[(0, 1), (1, 0), (1, 1)]
[(0, 0), (0, 1), (1, 0), (1, 1)]
[(0, 1), (1, 1)]
[(0, 0), (0, 7), (1, 7)] []
```

### Rules

- Between two steps of a thread, any steps of other threads can happen, and any entries of any buffers can move.
- The result counts when all threads have done all their steps. Buffers need not be empty at that time.
- `repair` puts a fence only between two steps of a thread, so `k` goes from 1 to the length of the thread minus 1. If there are several smallest solutions, it returns the one that comes first when the sorted lists are compared. If nothing is wrong, it returns `[]`.
- The results with the fences have to be the same set as `outcomes(threads, buffers=False)`.
- A thread can be empty. There are at most four threads and about ten steps in total. The threads that are passed in are not changed.

### Hints

<details>
<summary>Hint 1: what belongs to a situation?</summary>

How many steps each thread has done, what is in each buffer, what is in the memory, and what has been loaded so far. If all of it is made of tuples, a set can remember which situations you have seen.

</details>

<details>
<summary>Hint 2: the memory as a tuple</summary>

`tuple(sorted(memory.items()))` can be put into a set, and it is equal for equal contents.

</details>

<details>
<summary>Hint 3: from the smallest to the largest repair</summary>

List all places where a fence could stand. `itertools.combinations` gives all choices of 0, 1, 2, … of them, in an order that fits the rule.

</details>

## Theory

### Why nobody notices inside a thread

A thread finds its own stores in its buffer, so for itself everything happens in order. The delay can be seen only by another thread, and only if both exchange something through two variables. That is why one thread alone never needs a fence, and why these mistakes do not show up in a test with one thread.

Stores leave the buffer in the order in which they came. So another thread never sees the flag before the data, and the second example is safe. What can happen is that a store is delayed beyond a *later load* of the same thread. This is the one change of order that x86-64 allows for normal memory. ARM allows many more, and there the second example breaks too.

## Explanation

The first example is the heart of every lock that is made of plain variables: "I say that I want to enter, and then I look whether you do too." If both can read 0, both enter. One fence is not enough, since the thread without a fence can still delay its store. The search shows that both are needed.

A fence does not make a store faster. It makes the thread wait until its buffer is empty. This takes some dozens of cycles, so one looks for the smallest number of fences, and puts none "to be on the safe side".

In a program one does not write fences. In C, `atomic_store` with the default order lets the compiler write an instruction that empties the buffer. A mutex contains such an instruction too, so whoever uses locks for shared data never sees any of this. The buffers matter for the people who write the locks.

Tools like this one exist for real processors. Researchers describe the rules as a small machine, run all short programs through it, and compare with what millions of runs on hardware show.

## Afterwards

<details>
<summary>Why can both threads read 0 on x86-64, although each stores 1 before it loads?</summary>

Each store waits in the buffer of its own core. The load does not wait for it and reads the memory, where the store of the other core has not arrived yet.

</details>

<details>
<summary>What does a fence do?</summary>

It makes the thread wait until all its earlier stores have left the buffer and can be seen by everybody.

</details>

<details>
<summary>Which change of order can other threads see on x86-64?</summary>

A store can seem to happen after a later load of the same thread from another address. Two stores keep their order, and two loads too.

</details>
