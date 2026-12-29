---
name: clock-hybrid
title: An answer must not be older than its question (hybrid logical clocks)
tags: [distributed-systems, databases]
difficulty: Intermediate
---

## Statement

A database runs on many machines, and each new version of a row gets a time. The clocks of the machines differ by a few milliseconds. Now somebody reads a value on one machine, computes something from it and stores the result on another one, whose clock is a little late. The result gets an earlier time than the value that it came from. Whoever later asks for "the state at 12:00:00.000" may get the effect without its cause.

Lamport found a remedy in 1978: do not use the time at all, but a counter. Each event counts up by one, each message carries the number of its sender, and the receiver goes on from the larger one of the two. Then an effect always has a larger number than its cause. But nobody can ask such a counter for "yesterday at noon".

A *hybrid clock* has both. A stamp is a pair `(time, count)`. Pairs are compared by their first number, and by the second one if the first is equal. The stamps stay as close to the real time as possible, and the counter helps out where the clocks of the machines contradict each other.

Write the class `Clock(read, limit)`. `read()` returns the time that the machine believes it is, a whole number of milliseconds.

- `now()` returns the stamp of an event on this machine, for instance of a message that is being sent.
- `seen(stamp)` is called when a message with this stamp arrives, and returns the stamp of its arrival.

Each stamp is the *smallest* pair that is later than all that this machine has given out or seen so far, and whose time is at least `read()`.

### Example

Bob's clock is 600 milliseconds late.

```python
wall = {"ann": 1000, "bob": 400}
ann = Clock(lambda: wall["ann"], limit=2000)
bob = Clock(lambda: wall["bob"], limit=2000)

question = ann.now()
print(question, bob.seen(question), bob.now())
wall["bob"] = 999
print(bob.now())
wall["bob"] = 1001
print(bob.now())
```

```text output
(1000, 0) (1000, 1) (1000, 2)
(1000, 3)
(1001, 0)
```

By Bob's own clock, his answer would have been sent at 400, long before the question. The stamp takes over Ann's time and counts on from there. As soon as Bob's own clock has caught up, the counter begins at 0 again.

### Rules

- Time and count are whole numbers, and the smallest count is 0.
- `read()` may also go backward. The stamps never do.
- If a stamp that arrives is more than `limit` milliseconds ahead of `read()`, `seen` raises a `ValueError`. Then nothing of the clock has changed.
- Each call of `now` or `seen` reads the clock of the machine once.

### Hints

<details>
<summary>Hint 1: three wishes</summary>

The new stamp has to be larger than the last own one, larger than the one that arrived, and not earlier than the clock of the machine. Write down the smallest pair for each of these three wishes.

</details>

<details>
<summary>Hint 2: pairs can be compared</summary>

Python compares tuples in exactly the order that is needed here. So `max` works with them.

</details>

## Theory

### How far can a stamp be ahead of the real time?

The first number of a stamp is never invented. It has always been read from the clock of *some* machine, and has traveled on with messages. So it is the largest clock reading in the whole past of the event. If no clock is wrong by more than $\varepsilon$, then at the true time $t$ no stamp contains more than $t + \varepsilon$, and because of the own clock, none contains less than $t - \varepsilon$.

And the counter? It goes up only as long as the time stands still, that is, for at most $2 \varepsilon$ until the own clock has caught up. With clocks that are wrong by at most 5 milliseconds and a million events per second, it stays below 10,000 on one machine, and 16 bits are enough for it. The time fits into the other 48 bits of a normal whole number. 48 bits of milliseconds last for about 8,900 years.

## Explanation

A stamp that is later does not mean that one event caused the other. It is only guaranteed the other way around. Whoever wants to know if two events knew of each other needs [one number for each member](clock-causal-delivery). A hybrid clock saves this space and gives up the answer.

The limit protects against a machine whose clock is wrong by a year. Without it, a single message from there would lift all others into next year, and there is no way back, since stamps never become smaller. CockroachDB therefore refuses such stamps, and a machine that sees that its clock is far away from the others stops itself.

One gap stays open. If Ann stores something, *calls* Bob, and Bob then stores something on another machine, no message with a stamp has traveled between the machines. The database cannot know of the call, and Bob's stamp may be smaller. To close this gap as well, one has to [wait until the uncertainty has passed](dtx-commit-wait), as Google's Spanner does, or hand on the stamp over the phone.

If two machines give out the same pair, one adds the number of the machine as a third place. Then all events are in one order that is the same for everybody.

## Afterwards

<details>
<summary>What does a Lamport clock guarantee, and what not?</summary>

An effect has a larger number than its cause. But a larger number does not mean that one event knew of the other, and the numbers have nothing to do with the time of day.

</details>

<details>
<summary>What are the two parts of a hybrid stamp?</summary>

The largest clock reading that the event has heard of, and a counter for events that share this reading.

</details>

<details>
<summary>Why does a hybrid clock refuse stamps that lie far in the future?</summary>

Stamps never become smaller. One machine with a wrong clock would lift all others to its time for good.

</details>
