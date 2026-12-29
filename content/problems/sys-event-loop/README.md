---
name: sys-event-loop
title: One thread, and everybody gets served (an event loop)
tags: [concurrency, generators, operating-systems]
difficulty: Advanced
---

## Statement

A chat server has ten thousand open connections, and nearly all of them are silent. A thread for each would need gigabytes of memory for nothing but waiting. Instead, one thread can serve all of them. Each task runs until it has to wait and then says what it is waiting for, and the thread goes on with somebody else. The part that remembers who waits for what is the *event loop*. It is the core of Node.js, nginx and Python's asyncio, and it is a small program.

A task is a generator. Where it has to wait, it says `yield`:

- `yield 2.5` waits for 2.5 seconds;
- `value = yield task` waits until another task has ended, and gets what it has returned.

The time is not real. `loop.now` is a number that begins at 0, and when nobody can run, the loop puts it forward to the next moment at which somebody wakes up.

Write a class `Loop`.

- `start(generator)` returns a `Task` for the generator and puts it at the end of the queue of those that can run. It does not run yet.
- `run()` works until no task can run and none is asleep.

A `Task` is given. It has the attributes `generator`, `done`, `result`, `error`, and `waiting`, a list for those who wait for it.

### Example

`asks` needs two answers of 3 and 2 seconds and gets both after 3. The task `computes` does not wait but works for 4 seconds in one piece, and all others stand still.

```python
def answers(text, seconds):
    yield seconds
    print(f"{loop.now:4} {text} is there")
    return len(text)

def asks():
    first = loop.start(answers("weather", 3))
    second = loop.start(answers("news", 2))
    total = (yield first) + (yield second)
    print(f"{loop.now:4} both, {total} letters")

def computes():
    yield 2.5
    loop.now += 4

loop = Loop()
loop.start(asks())
loop.run()

loop = Loop()
loop.start(asks())
loop.start(computes())
loop.run()
```

```text output
 2.0 news is there
 3.0 weather is there
 3.0 both, 11 letters
 2.0 news is there
 6.5 weather is there
 6.5 both, 11 letters
```

In the second run, the weather is there at second 3, but the loop is busy until 6.5 and nobody notices.

### Rules

- The queue is fair: who gets into it first runs first. A task runs until its next `yield` or its end.
- At a `yield` with a number, the task sleeps until `now` plus this number. When the queue is empty, `now` moves to the earliest time at which somebody wakes up, unless this time has passed already. Then all who are due get into the queue, in the order of their times, and with equal times in the order in which they fell asleep.
- Sleepers are only looked at when the queue is empty. `yield 0` is therefore a way to let all others go first.
- If a task ends, `done` becomes `True` and `result` what it has returned. Those who were waiting get into the queue, in the order in which they began to wait. If the task was done before, whoever waits for it goes to the end of the queue at once.
- If an exception leaves a task, `done` becomes `True`, and the exception is stored in `error`. It is raised again at the `yield` of everybody who waits for the task. If nobody ever waits, it stays in `error`, and `run` goes on.
- A task may be started before `run` and by other tasks.

### Hints

<details>
<summary>Hint 1: talking to a generator</summary>

`generator.send(value)` goes on after the `yield`, which gives `value`, until the next `yield`, whose value it returns. The first time, the value has to be `None`. At the end, `StopIteration` is raised, and its attribute `value` is what was returned. `generator.throw(error)` goes on with an exception.

</details>

<details>
<summary>Hint 2: two containers</summary>

A queue (`deque`) of those who can run, each together with what they have been waiting for. And a heap of those who sleep. A number that counts up keeps equal times in order, and prevents two tasks from being compared.

</details>

<details>
<summary>Hint 3: waiting for a task</summary>

If the other task is done, the one that waits can be put into the queue at once. If not, it is put into the list `waiting` of the other one, and whoever ends a task takes care of that list. What has to be passed on in both cases is the ended task itself, since it knows its result and its error.

</details>

## Explanation

Nothing here happens at the same time. The two answers take 3 seconds and not 5, because *waiting* can overlap. Work cannot. That is what `computes` shows, and it is the most frequent illness of such servers: somebody sorts a large list or resizes a picture in the loop, and for this time ten thousand people wait. Such work belongs into a thread or a process of its own.

A real loop differs in a single place. When nobody can run, it does not put a number forward, but asks the operating system: wake me up when data arrives on one of these connections, or at the latest when the next sleeper is due. In Linux this call is `epoll_wait`. Everything else is as you have written it. `await` in Python is a relative of `yield`, and a coroutine is driven with the same `send`.

There is something pleasant in this way of working. Between two `yield`s nobody else runs. A counter can be read and changed without a lock, as long as there is no waiting in between. As soon as there is, [everything that can go wrong with two buyers](txn-interleavings) can go wrong here too, with a single thread.

An error that nobody waits for is a trap in every such library. Here it stays in `error`, and nobody hears of it. Python prints "Task exception was never retrieved" when it clears the task away, often much later. It is best to have a place where each task is waited for.

## Afterwards

<details>
<summary>How can one thread serve thousands of connections?</summary>

Most of them are waiting. Each task gives the thread back when it has to wait, and the loop goes on with one that can run. Only the state of each task is kept, some hundred bytes instead of a thread.

</details>

<details>
<summary>What happens if a task in an event loop calculates for one second?</summary>

Nobody else runs during this second, because a task is never interrupted. All connections wait. Long calculations belong into another thread or process.

</details>

<details>
<summary>Is a lock ever needed in a program with a single event loop?</summary>

Not between two points of waiting, because nobody else can run there. But if a task reads something, waits, and then writes, another one can have changed it meanwhile.

</details>
