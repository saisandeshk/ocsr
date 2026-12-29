---
name: dbwal-group-commit
title: One write for fifty customers (group commit)
tags: [databases, transactions, performance]
difficulty: Beginner
---

## Statement

A transaction is safe when its entry in the log is on the disk. To bring it there takes a *flush*, about a millisecond on a good disk, and there can be only one at a time. So a database can do 1,000 transactions in a second, however many processors it has. Real ones do fifty times as many, on the same disk. The trick needs no new hardware: a flush saves everything that is in the log at the moment when it begins. Whoever arrives while one is running waits, and the next flush serves all of them at once.

`arrive`, `(N,)`, holds the times at which transactions want to commit, from the first to the last. `flush` is how long one flush takes. Write two functions. Both return the times at which the commits are safe, as an array `(N,)`.

- `one_by_one(arrive, flush)`: each commit has a flush of its own, in the order in which they come. A flush begins when the commit is there and the flush before has ended.
- `grouped(arrive, flush, delay=0.0)` returns a pair: the times, and how many flushes there were. When the disk is free and somebody is waiting, `delay` more passes, and then a flush begins. It saves everybody who has arrived until that moment, that moment included.

### Example

One flush takes 1 ms. How long does a commit take on average, in milliseconds, and how many share a flush?

```python
rng = np.random.default_rng(0)
for per_ms in (0.1, 0.9, 2, 50):
    arrive = np.cumsum(rng.exponential(1 / per_ms, size=20_000))
    alone = np.mean(one_by_one(arrive, 1.0) - arrive)
    done, flushes = grouped(arrive, 1.0)
    together = np.mean(done - arrive)
    print(f"{per_ms:4} {alone:8.2f} {together:5.2f} {20_000 / flushes:5.1f}")
```

```text output
 0.1     1.05  1.05   1.0
 0.9     4.93  1.34   1.3
   2  4968.11  1.47   2.1
  50  9801.25  1.50  50.0
```

At two commits per millisecond, the first way does not keep up, and the queue only grows. The second way takes about 1.5 ms, whether 2 or 50 arrive in a millisecond.

### Rules

- The disk is free at the beginning. `arrive` never falls, and several commits may come at the same time.
- With `delay`, the time runs from the moment when the disk is free *and* the first commit is waiting. A commit that arrives during the delay is saved as well.
- `arrive` may be empty: then the result is an empty array, and there is no flush. `flush` is greater than 0 and `delay` at least 0.
- 100,000 commits should take less than a second. `arrive` is not changed.

### Hints

<details>
<summary>Hint 1: one at a time</summary>

Keep one number: when the disk is free. The next commit begins at the later one of two times. Which two?

</details>

<details>
<summary>Hint 2: who is in the group?</summary>

If you know when the flush begins, all that arrived until then are in it. `arrive` is sorted, so `np.searchsorted(arrive, begin, side="right")` says how many that are. The next group starts behind them.

</details>

## Theory

### Why it takes a flush and a half

If many commits arrive, the disk is never idle: one flush follows the other. Somebody who comes at a random moment finds one that is running, and it takes half a flush on average until it ends. Then their own begins, and takes a whole one. Together this is 1.5 flushes, however many others are waiting too.

If hardly anybody comes, the disk is free, and a commit takes one flush.

### Why one by one breaks down

With $\lambda$ commits per flush, the disk is busy for a share $\lambda$ of the time. For random arrivals, the mean time from the arrival to the end is

$$1 + \frac{\lambda}{2\,(1 - \lambda)}$$

flushes. At $\lambda = 0.9$ this is 5.5. (The example shows a little less, because a queue that full needs more than 20,000 commits to reach its mean.) When $\lambda$ comes close to 1 it grows without limit, and above 1 there is no mean at all. In a group, the size adapts: the more are waiting, the more are served by the next flush.

## Explanation

Nobody has to set the size of the groups. It follows from the load, and this is what makes the method so good: with few commits nobody waits for others, and with many the work per commit falls.

The argument `delay` exists in PostgreSQL as `commit_delay`. It can make groups larger when flushes are short and many commits come at the same time. With one commit per 10 ms it only makes each of them slower. So PostgreSQL waits only if at least five other transactions are active, and the default is not to wait.

A frequent mistake in the simulation is to put those who arrive *during* the flush into it. Their entries were not in the log when it was written. In a real database that would mean to report a commit as safe that is not.

The same idea is at work wherever a step has a fixed cost: Kafka collects messages before it sends them, a network card collects packets before it calls the processor, and Raft puts many entries into one message.

If one can live with losing the last moments after a crash, PostgreSQL can also report a commit before the flush (`synchronous_commit = off`). The database stays consistent then, but some of the last transactions are gone.

## Afterwards

<details>
<summary>How can a database commit 50,000 transactions per second on a disk that does 1,000 flushes per second?</summary>

One flush saves all entries that are in the log when it begins. Everybody who arrives during a flush is served together by the next one, 50 at a time.

</details>

<details>
<summary>How long does a commit wait on a busy disk with group commit, and why?</summary>

About one and a half flushes: half of the one that is running, and its own.

</details>
