---
name: cap-little
title: How many at the same time? (Little's law)
tags: [system-design, performance, estimation]
difficulty: Beginner
---

## Statement

A program needs a connection to the database for each request, and connections are expensive. How many should there be? The log has the answer: for each request, it says when it began and when it ended. From this one can read off how many were in progress at each moment.

For the mean of this number, there is a rule that needs hardly any calculation, and no assumption about how the requests are spread. It is called *Little's law*. For the number of connections, the mean is not enough, and you will see by how much.

`log` is a list of pairs `(start, end)` with `start < end`, in any order. A request is in progress from `start` on, and at the moment `end` it is no longer. The time that is looked at begins with the first start and ends with the last end.

Write two functions.

- `in_progress(log)` returns the pair of the mean and the largest number of requests in progress. The mean is taken over time: two requests for 3 seconds and none for 1 second give 1.5.
- `pool_size(log, share)` returns the smallest number $c$ such that *more than* $c$ requests were in progress during at most the share `share` of the time.

### Example

40 requests a second for five minutes, and each takes 50 milliseconds on average.

```python
rng = np.random.default_rng(0)
starts = np.sort(rng.uniform(0, 300, 12_000))
ends = starts + rng.exponential(0.05, 12_000)
log = list(zip(starts.tolist(), ends.tolist()))

mean, peak = in_progress(log)
span = max(ends) - min(starts)
print(round(mean, 4), peak)
print(round(len(log) / span * float(np.mean(ends - starts)), 4))
print([pool_size(log, share) for share in (0.5, 0.05, 0.01, 0.001, 0)])
```

```text output
1.981 11
1.981
[2, 4, 6, 8, 11]
```

The rate times the mean duration, in the second line, is exactly the mean number in the first one. With two connections, there would be a line of people waiting during a third of the time.

### Rules

- If one request ends at the time at which another one starts, they are not in progress together.
- The log is not empty, and it is not changed. Times are numbers of any size.
- `share` is between 0 and 1. With 0, the result is the largest number, with 1 it is 0.
- The log may have 200,000 entries. So do not compare each with each.

### Hints

<details>
<summary>Hint 1: only the moments at which something changes</summary>

Make a list of all starts and ends and sort it. At a start, the number goes up by one, at an end it goes down. Between two neighbors in the list, it stays the same. What has to come first if a start and an end have the same time?

</details>

<details>
<summary>Hint 2: one table for both functions</summary>

For how many seconds were exactly 0, 1, 2 and so on in progress? Both answers can be read from this table.

</details>

## Theory

### Why the rule needs no assumption

Draw each request as a bar of height 1 above the time axis, from its start to its end. Put the bars on top of each other. The height at the time $t$ is the number $N(t)$ in progress. Now compute the area in two ways.

- Column by column: the mean height times the length $T$ of the time, that is $\bar N \, T$.
- Bar by bar: the sum of all durations, which is the number $n$ of requests times the mean duration $\bar W$.

It is the same area. So

$$
\bar N \, T = n \, \bar W \qquad \text{and thus} \qquad \bar N = \frac{n}{T} \, \bar W = \lambda \, \bar W
$$

where $\lambda = n / T$ is the rate. Nothing was said about when the requests come, how different they are, or in which order they are served.

## Explanation

The rule can be used in three directions. If you know two of the numbers, you have the third. A service gets 2,000 requests a second, and there are always 500 in progress: then each takes a quarter of a second, even if nobody has ever measured it. If the database suddenly needs twice as long, twice as many connections are in use, though there is not a single request more. This is how a slow database brings down the programs in front of it.

The mean is not the size that one needs. When requests come at random, the number in progress goes up and down, and the smaller the mean, the wilder this is in proportion. For independent requests, it follows a Poisson distribution with the variance $\bar N$. So one needs about $\bar N$ plus a few times $\sqrt{\bar N}$. With a mean of 2, this is three times as many, and with a mean of 1,000 only ten percent more. This is the reason why one large pool for all is better than many small ones.

A larger pool is not always better, though. A database with 16 processors does not work faster on 500 queries than on 30. It works on all of them slowly. Then it is better to let requests wait in front of the pool.

The law holds over a long time, or if nothing is in progress at the beginning and at the end. If one cuts a window out of the middle, requests stick out at the edges.

## Afterwards

<details>
<summary>What does Little's law say?</summary>

The mean number in progress is the rate at which requests arrive times the mean time that each one stays.

</details>

<details>
<summary>A service gets 300 requests a second, and each takes 200 ms. How many are in progress on average?</summary>

$300 \cdot 0.2 = 60$.

</details>

<details>
<summary>Why is the mean number in progress a poor size for a pool of connections?</summary>

The number varies around the mean. With a pool of this size, somebody waits about half of the time. For small means one needs a multiple of it.

</details>
