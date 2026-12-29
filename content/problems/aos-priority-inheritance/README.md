---
name: aos-priority-inheritance
title: The important one waits for the unimportant one (priority inversion)
tags: [operating systems, scheduling, locks]
difficulty: Advanced
---

## Statement

In 1997 a small robot landed on Mars, and after a few days its computer began to restart by itself. The most important task on board waited for a lock. An unimportant task held it, and would have given it back in a moment. But it did not get to run, because a third task, more important than it and less than the first, was busy. A watchdog saw that the most important task did not move, and pulled the plug.

You will replay such a thing. A task has a start, a priority, and its steps as a text:

- `.` is one tick of work.
- A capital letter such as `A` takes the lock of this name. If another task has it, this one is blocked.
- The small letter `a` gives it back.

So `Task(2, 9, ".A..a")` comes at tick 2, has the priority 9, works for one tick, and then for two ticks with the lock.

At each tick, the most important task that has come, is not finished and is not blocked gets the processor. If its next step is a capital letter, it takes the lock, which costs no time, and it is asked again who is to run at this tick. Otherwise it works for the tick. Small letters that follow directly are done at the end of the same tick.

Write `simulate(tasks, inherit)`. If `inherit` is true, a task that holds a lock counts as at least as important as every task that is blocked by this lock. This goes on along a chain: if 2 waits for 1, and 1 waits for 0, then 0 counts as at least as important as 2.

Return two things: a text with the number of the task that ran at each tick, or `-` if nobody could, and a list with the tick at whose end each task was finished.

### Example

Task 0 is unimportant and holds the lock for four ticks. Task 1 is the important one. Task 2 needs no lock at all.

```python
tasks = [Task(0, 1, "A....a"), Task(2, 9, ".A.a"), Task(2, 5, "." * 8)]
for inherit in (False, True):
    line, finished = simulate(tasks, inherit)
    print(line, finished)
```

```text output
00122222222001 [13, 14, 11]
00100122222222 [5, 6, 14]
```

Without inheritance, the task with the priority 9 is finished last of all, at tick 14. With it, it only waits for the lock.

### Rules

- A larger number is more important. Of equally important tasks, the one that comes first in the list runs.
- Being raised ends at once when the lock is given back, or when nobody waits for it any more.
- A lock that nobody waits for raises nobody.
- The line ends when all tasks are finished. A tick is counted from 0, so a task that runs only at tick 0 is finished at 1.
- The last step of each task is a tick of work or a lock that is given back. No text begins with a small letter. Every lock is given back by the task that took it.
- There are at most ten tasks, and no two of them ever wait for each other in a ring.
- The tasks are not changed. `Task` is given.

### Hints

<details>
<summary>Hint 1: what has to be remembered</summary>

For each task the place in its text, and for each lock who has it. Who is blocked follows from these two: look at the next letter. What the raised priorities are follows as well. If you compute them anew each time, there is nothing to take back later.

</details>

<details>
<summary>Hint 2: along the chain</summary>

Begin at each task that is blocked and go to the one that has the lock, from there to the one that this one waits for, and so on. Raise everybody whom you meet.

</details>

<details>
<summary>Hint 3: taking a lock costs no tick</summary>

Let one round of the loop do one thing: take one lock, or work for one tick. After a lock was taken, the next round chooses again, and the tick is still the same.

</details>

## Theory

### How long can the important one wait?

Without inheritance there is no limit. Every task in the middle, however long it runs, adds its whole time, though it has nothing to do with the lock.

With inheritance, the holder of the lock runs before everybody in the middle. So the wait for one lock is at most the time for which a less important task holds it. That time is known when the program is written, and one can keep it short. This is what a system with deadlines needs: not that it is fast on average, but that there is a limit.

### Why the chain matters

If only the direct holder were raised, take three tasks: 2 waits for 1, and 1 waits for 0. Task 1 is raised, but it cannot run. Task 0 could, and has not been raised, so the middle runs before it. The inversion is back, one step further down.

## Explanation

Nothing is stored about who has been raised. The priorities are computed from the locks at each choice. In a kernel this would be too slow, so it keeps the raised priority with the task and corrects it whenever somebody begins or stops to wait. That is where the mistakes are made: a task has two locks, gives one back, and must fall only as far as the other one demands.

The robot, Mars Pathfinder, had the cure on board. Its operating system could give a lock this property with a flag, and the flag was off. The engineers found the cause with a copy on Earth that recorded every switch between tasks, and turned the flag on from there. The lock itself was hidden inside of a library function, and nobody had thought of it as one.

There is a second method, the *priority ceiling*: each lock knows the highest priority of all tasks that may ever take it, and whoever takes it gets this priority at once. That needs no chain, and on a single processor two tasks can then never wait for each other. But one has to know all users of each lock beforehand.

In Linux, a normal lock does not inherit. For programs, `pthread_mutexattr_setprotocol` with `PTHREAD_PRIO_INHERIT` asks for it.

## Afterwards

<details>
<summary>What is priority inversion?</summary>

An important task waits for a lock that an unimportant one holds, and a third one in between keeps the holder from running. So the important task waits for one that has nothing to do with it, without a limit.

</details>

<details>
<summary>What does priority inheritance do?</summary>

Whoever holds a lock counts as at least as important as everybody who waits for it, also over several locks in a row. So it runs, gives the lock back soon, and falls back to its own priority.

</details>

<details>
<summary>How long does the most important task wait for a lock at most, with inheritance?</summary>

As long as a less important task holds the lock. Tasks that do not need it add nothing.

</details>
