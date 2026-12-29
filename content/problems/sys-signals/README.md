---
name: sys-signals
title: Five children end, and one signal arrives (pending and blocked)
tags: [processes, signals]
difficulty: Intermediate
---

## Statement

A signal is a note from the kernel to a process: a child has ended, somebody has pressed Ctrl+C, the time is up. The process stops what it does and runs a function of its own, the *handler*. It looks like a message, but it is less than that. For each kind of signal the kernel keeps one bit, *pending* or not, and a bit cannot count.

You write the part of the kernel that deals with one process, `Process()`. Signals are the numbers 1 to 31.

- `handle(signal, action)` says what this signal does from now on: a function, or `"ignore"`, or `"default"`, which is what holds at the beginning.
- `send(signal)`: the signal becomes pending, and is delivered at once if it is not blocked.
- `mask(signals)` makes this set the blocked signals, all others are not blocked, and returns the set that was blocked before. What is pending and no longer blocked is delivered at once.
- `pending` is the set of the signals that wait, and `ended` is `None`, or the number of the signal that ended the process.

*Delivered* means that the signal is taken out of `pending`, and then its action happens. A function is called with the process as its only argument. While it runs, its own signal is blocked too, besides those that are blocked already. When it returns, the blocked signals are the same as before it was called. The default action ends the process, except for 17 (a child has ended), 18, 23 and 28, for which nothing happens.

### Example

Five children end while the process is busy and has blocked signal 17. The first handler collects one child per signal, as if each child had sent a message of its own.

```python
for collect_all in (False, True):
    ended = []

    def on_child(process):
        ended.pop()
        while collect_all and ended:
            ended.pop()

    process = Process()
    process.handle(17, on_child)
    before = process.mask({17})
    for child in range(5):
        ended.append(child)
        process.send(17)
    process.mask(before)
    print(len(ended), "children were never collected")
```

```text output
4 children were never collected
0 children were never collected
```

### Rules

- If several signals can be delivered, the smallest number comes first, and after each action it is decided anew. This is a choice for this problem: POSIX leaves the order open.
- A handler can call `send` and `mask` itself. A signal that is sent in a handler and is not blocked interrupts it: its action is finished before `send` returns.
- Signals 9 and 19 cannot be blocked, caught or ignored. `mask` leaves them out without an error, and what it returns never contains them. `handle(9, …)` raises a `ValueError`, and for 19 too. Signal 9 always ends the process. Nobody sends 19 to 22.
- Which action a signal has is looked up when it is delivered, and not when it is sent. So a blocked signal is pending even if it is ignored.
- Once the process has ended, nothing is delivered any more, and `ended` does not change.
- `pending` may be read from outside. The sets that are passed in are not changed, and `mask` returns a set that does not change later.

### Hints

<details>
<summary>Hint 1: one method that is called often</summary>

A signal can become deliverable in three ways: it is sent, it is no longer blocked because of `mask`, or it is no longer blocked because a handler has returned. Write one method that delivers everything that can be delivered, and think about where it is called.

</details>

<details>
<summary>Hint 2: what happens inside a handler</summary>

The handler calls `send`, and `send` calls your method again, in the middle of the first call. That is right, and it is what happens on a real stack. What has to be true about `pending` and about the blocked signals before you call the handler?

</details>

## Explanation

`send` sets a bit. If the bit is set already, nothing changes, and the second signal is lost. That is not a fault of the kernel. It is what a signal means: "at least one of these has happened since you last looked". So a handler for ended children asks for all of them in a loop, until there is none left.

The bit is cleared before the handler is called and not after it. If it were cleared after it, a child that ends while the handler runs would be lost for good. In the right order the signal becomes pending again, waits until the handler returns, since its own signal is blocked, and the handler runs once more.

`mask` returns the old set, so that a function can block something and restore what was there. Whoever writes `mask(set())` at the end instead unblocks signals that the caller had blocked for a reason.

On Linux you can see the two sets of any process as numbers with a bit for each signal, in `/proc/<number>/status` at `ShdPnd` and `SigBlk`. The order has a surprise there. If 10 and 12 are both pending and get unblocked, the kernel starts with 10, but 12 interrupts it before its first instruction. So the handler of 12 runs first.

A handler interrupts the program at any place, also in the middle of `malloc` or `printf`. If it calls the same function, it meets data that is half changed. The safe way is to set a variable in the handler and to do the work outside.

## Afterwards

<details>
<summary>A signal is sent five times while it is blocked. How often does the handler run afterwards?</summary>

Once. A signal is one bit per kind and process, so the kernel does not count.

</details>

<details>
<summary>How does a handler for ended children have to be written?</summary>

As a loop that collects children until none is left that has ended. One signal can stand for several children.

</details>

<details>
<summary>What does it mean that a signal is blocked, and how is that different from ignored?</summary>

A blocked signal waits, and it is delivered when it is no longer blocked. An ignored one is delivered and has no effect.

</details>
