---
name: dtx-commit-wait
title: Wait until the time is surely past (TrueTime)
tags: [distributed systems, clocks, transactions]
difficulty: Advanced
---

## Statement

You take your boss off the list of those who may see your album. Then you put up a photo of a party. The list lies on one machine, and the photos on another. If each machine marks its write with the time of its own clock, and the second clock is a little behind, the photo gets the *earlier* time. Somebody who looks at both machines "as of" a time in between sees the photo and the old list.

No two clocks agree exactly. Google's Spanner does not pretend that they do. Its clocks answer with an interval: the true time is surely not before the first number, and surely not after the second. That is enough to put all writes of the whole world into the right order.

Write a class `Store`, one machine that keeps every version of its values.

- `Store(clock)` is an empty machine. `clock.now()` returns the pair `(earliest, latest)`. `clock.sleep()` lets one tick pass.
- `write(key, value)` gives the new version the time `latest`, asked once at the beginning. Then it waits until this time is surely past, which means that the *earliest* possible time is greater than it. Only then is the write done. It returns the time of the version.
- `read(key, time)` returns the value that the key had at this time: that of the newest version whose time is not greater. If there is none, return `None`. The answer must hold for ever, so a `read` as well first waits until `time` is surely past.

### Example

The clock of the album is 7 ticks ahead, that of the photos 7 ticks behind. Both know that they may be wrong by 7.

```python
world = World()
album, photos = Store(Clock(world, 7, 7)), Store(Clock(world, -7, 7))
album.write("boss", "may look")
begin = world.time
removed = album.write("boss", "may not look")
print("waited", world.time - begin, "ticks")
posted = photos.write("party", "photo")
print(removed, posted, removed < posted)
for time in (removed, posted):
    print(album.read("boss", time), "|", photos.read("party", time))
```

```text output
waited 15 ticks
1029 1030 True
may not look | None
may not look | photo
```

Whoever sees the photo sees the new list too. With the plain clocks and no waiting, the list would have been changed at "1022" and the photo put up at "1008", both at the true time 1015.

### Rules

- All times are whole numbers. Before each `clock.sleep()`, ask the clock again.
- A time $s$ is surely past if `clock.now()[0] > s`. If that is so at the beginning, there is no waiting.
- A write waits even if nobody else is writing.
- Two versions of one machine never have the same time. The waiting takes care of that by itself.
- Values are never `None`.
- `World` and `Clock` are given. A `Store` uses only `now` and `sleep` of its clock.

### Hints

<details>
<summary>Hint 1: one wait for both</summary>

`write` and `read` wait for the same thing: that a given time is surely past. That is a loop of two lines, and a good method of its own.

</details>

<details>
<summary>Hint 2: in which order do the versions lie?</summary>

After a write, the earliest possible time is greater than its time. The next write asks for the latest possible time. What does that say about the order of the times in the list, and about where the newest one stands?

</details>

## Theory

### Why the order comes out right

Let write 1 be done before write 2 begins, on any two machines. Call the times $s_1$ and $s_2$, and let $\tau$ be the true time at which write 1 returns.

- Write 1 has waited until $s_1$ was surely past, so $s_1 < \tau$.
- Write 2 begins after $\tau$ and takes the latest time that it can be. The true time is not after that, so $\tau \le s_2$.

Together, $s_1 < \tau \le s_2$. The true time stands between the two, though no machine ever knows it.

If either half is missing, it breaks. Without the wait, $s_1$ may lie in the future. With a time from the middle of the interval, $s_2$ may lie in the past.

### What it costs

Let the clock be wrong by $w$ and the error be $\varepsilon$. The write takes $s = t + w + \varepsilon$ at the true time $t$. It is surely past when $t' + w - \varepsilon > s$, so when

$$t' - t > 2\varepsilon$$

The clock's own mistake $w$ cancels. A write takes twice the *uncertainty*, however right the clock is by chance. That is why Google put GPS receivers and atomic clocks into its data centers: better clocks make a faster database. The Spanner paper of 2012 reports an error that swings between 1 and 7 milliseconds.

## Explanation

A `read` in the past costs nothing: no lock, no question to another machine. One picks a time and asks every machine for its state at that time, and the pieces fit together. A report over all data can run for an hour while others write, and shows one single moment.

Why must a `read` in the near future wait? Suppose it answered at once with the newest version, and a moment later a write got a smaller time than the one that was asked for. The same question would then have another answer. After the wait, every later write gets a greater time.

In the real system, more happens during the wait. The new version is copied to a majority of its group at the same time, which often takes longer than the wait, so that little of it is felt. And a transaction over several machines uses [two-phase commit](dtx-two-phase-commit): each machine names a time that is late enough for it, and the coordinator takes the largest.

CockroachDB runs on ordinary machines, whose clocks may differ by hundreds of milliseconds. Waiting for that at each write would be too long. It does not wait, but a read that finds a version a little ahead of its own time starts again with a later one.

## Afterwards

<details>
<summary>Which time does Spanner give to a write, and what does it do before it answers?</summary>

The latest time that it can be, by the interval of the clock. Then it waits until the earliest possible time is greater. So the time of the write is surely past when anybody hears of it.

</details>

<details>
<summary>How long does a write wait, if the clocks may be wrong by ε?</summary>

About $2\varepsilon$. How wrong the clock really is does not matter, only how wrong it might be.

</details>

<details>
<summary>What do you gain if every write has a time that respects the true order?</summary>

One can read all machines as of one time, without locks, and see a state that has really existed. Whoever sees a write also sees everything that was finished before it began.

</details>
