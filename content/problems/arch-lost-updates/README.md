---
name: arch-lost-updates
title: Twice the load, four times as many lost updates (replicated caches)
tags: [architecture, caching, replication, probability]
difficulty: Intermediate
---

## Statement

When the sale of tickets begins, no database can keep up. So each server has all the data in its own memory, answers from there, and tells the others about each change a moment later. This is very quick, and there is no bottleneck. But "a moment later" is not "at once". If two servers change the same entry within this moment, neither of them knows of the other. In the end, the later change is everywhere, and the earlier one is gone. The customer had seen an "ok".

How often does this happen? One can count it in a log, and one can calculate it in advance, before the system is built. You will do both.

An *update* is a triple `(time, server, key)`. It is *lost* if another server changes the same key at the same time or later, but less than `latency` seconds later. (The server itself knows its own changes.)

- `lost(updates, latency)` counts the lost updates in a list that is sorted by time. If two updates have the same time, the one further back in the list is the later one.
- `expected(rate, servers, keys, latency)` returns the mean number of updates that are lost per second. There are `rate` updates per second. They come at random moments, independently of each other, and each one hits any of the servers and any of the keys with the same probability.
- `highest_rate(servers, keys, latency, allowed)` returns the number of updates per second at which exactly `allowed` of them are lost per second on average.

### Example

Five servers, 50,000 keys, and a change needs a tenth of a second to reach the others. Then the same number of updates again, but half of them go to a hundred popular keys.

```python
rng = np.random.default_rng(0)

def measured(rate, seconds, popular=0.0):
    n = rate * seconds
    keys = rng.integers(0, 50_000, n)
    keys[rng.random(n) < popular] %= 100
    times, servers = np.sort(rng.uniform(0, seconds, n)), rng.integers(0, 5, n)
    updates = list(zip(times.tolist(), servers.tolist(), keys.tolist()))
    return lost(updates, 0.1) / seconds

for rate in (1000, 2000, 4000):
    print(rate, round(expected(rate, 5, 50_000, 0.1), 1), measured(rate, 100))
print(measured(1000, 100, popular=0.5))
print(round(highest_rate(5, 50_000, 0.1, allowed=0.01)))
```

```text output
1000 1.6 1.57
2000 6.4 6.27
4000 25.5 25.95
164.79
79
```

Each doubling of the load makes the number about four times as large. And with popular keys, the same load is a hundred times as bad.

### Rules

- `latency` is greater than 0, and so are `rate` and `keys`. There may be a single server. Then nothing is lost.
- An update counts at most once, no matter how many others collide with it.
- A distance of exactly `latency` is not a collision anymore.
- For `highest_rate`, there are at least two servers, and `allowed` is greater than 0. The result has to be right to a millionth of its value.
- `lost` handles 100,000 updates in a fraction of a second, also if all of them concern the same key.

### Hints

<details>
<summary>Hint 1: which later update is the dangerous one?</summary>

For each update, only the *next* one of the same key by a different server matters. If you go through the list from the end, it is enough to remember a little for each key.

</details>

<details>
<summary>Hint 2: a server that writes ten times in a row</summary>

For each key, remember the most recently seen update, and also the most recently seen one that came from a different server than this one. One of the two is always the right answer.

</details>

<details>
<summary>Hint 3: the probability that nothing comes</summary>

If something happens $a$ times per second on average, at random moments and independently, then the probability that it does not happen for $t$ seconds is $e^{-a t}$.

</details>

## Theory

### Where the square comes from

Take one update. It is lost if another server changes the same key within the next $L$ seconds. Updates of this key by *other* servers come at a rate of

$$
a = \frac{R}{K} \cdot \frac{N - 1}{N}
$$

with $R$ updates per second in total, $K$ keys and $N$ servers. At least one of them comes within the time $L$ with the probability $1 - e^{-aL}$. There are $R$ updates per second, so

$$
R \left( 1 - e^{-aL} \right) \approx R \cdot a L = \frac{R^2 L}{K} \cdot \frac{N - 1}{N}
$$

are lost per second. The approximation holds as long as $aL$ is small. So the load enters with its *square*: twice as many updates, each with twice the danger. The number of servers hardly matters, as soon as there are more than a few. Half the latency gives half the losses, and so do twice as many keys.

## Explanation

The formula assumes that all keys are equally popular. They never are. In the example, half of the updates go to a hundred keys, and this is enough to make the result a hundred times as large. When tickets are sold, *everybody* wants the seats of the same evening. So calculate with the popular keys and not with the average, and measure how popular they are.

What can one do?

- Send all changes of a key to the same server. Then there is a single one that decides about it, and the others have copies for reading. The popular key is then the limit again, but only this one.
- Store something that can be merged. "Three less" from one server and "two less" from another can be added up, while "now 17" and "now 18" cannot.
- Notice the collision and keep both, with [a version for each server](repl-version-vectors), and let the program or the customer decide.
- Decide in the database whether the order is valid, and use the copies only for showing.

For the number of tickets that are still left, on a page that shows "a few left", losing an update does not matter. For the question of who has seat 14 in row 7, it does. The method fits the first one, and the second one needs a single place that decides.

An update that is lost here is the same thing as the lost update between [two transactions](txn-interleavings) in one database. There, the time of danger is the time between reading and writing. Here, it is the way over the network.

## Afterwards

<details>
<summary>Why does twice the load lead to four times as many lost updates?</summary>

There are twice as many updates, and for each of them the probability is twice as large that another one hits the same key shortly afterward.

</details>

<details>
<summary>How can several servers count down the same number without losing anything?</summary>

They exchange the changes and not the results. "Three less" and "two less" can be added up in any order.

</details>

<details>
<summary>Why is a calculation with the average number of updates per key much too optimistic?</summary>

A few keys get most of the updates, and because of the square, these few decide the result.

</details>
