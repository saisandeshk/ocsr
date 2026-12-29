---
name: design-cache-ttl
title: How old may an answer be? (time to live)
tags: [system-design, caching, probability]
difficulty: Intermediate
---

## Statement

A page shows a name and a picture, and the database is asked for them a hundred times a second. So one keeps a copy and uses it for the next minute. Now the database is quiet, and people complain: they have changed their picture, and the old one is still there. A shorter time makes the complaints go away and the load come back. Between these two, one number has to be chosen, the *time to live* of the copy. How many reads does it save, and how many answers are out of date?

The requests for one entry come at random times, $\lambda$ per second on average. Independently of them, the entry is changed at random times, $\mu$ per second on average. A request that finds no valid copy is a *miss*: it asks the database, and the copy is valid for the time $T$ from then on. All requests within this time are *hits* and get the copy. An answer is *stale* if the entry has changed since the copy was made.

Write four functions.

- `count(requests, changes, ttl)` goes through a real history. `requests` and `changes` are sorted lists of times. It returns the pair of the number of misses and the number of stale answers. The copy that was made at the time $t$ is used for requests *before* $t + T$.
- `hit_rate(rate, ttl)` returns the share of hits among all requests that is to be expected, with $\lambda$ as `rate`.
- `stale_share(rate, changes, ttl)` returns the share of stale answers among all requests that is to be expected, with $\mu$ as `changes`.
- `longest_ttl(rate, changes, limit)` returns the longest time to live for which the share of stale answers is at most `limit`.

### Example

First a hundred requests a second, and one change every ten minutes. Below it a random history with ten requests a second and one change a minute, next to what the formula says.

```python
for ttl in (0.1, 1, 10, 60, 600):
    print(f"{ttl:5} {hit_rate(100, ttl):.4f} {stale_share(100, 1 / 600, ttl):.4f}")
print(round(longest_ttl(100, 1 / 600, 0.001), 2))

rng = np.random.default_rng(0)
requests = np.cumsum(rng.exponential(1 / 10, 10**5)).tolist()
changes = np.cumsum(rng.exponential(60, 300)).tolist()
misses, stale = count(requests, changes, 20)
print(misses, stale / 10**5, round(stale_share(10, 1 / 60, 20), 5))
```

```text output
  0.1 0.9091 0.0001
    1 0.9901 0.0008
   10 0.9990 0.0083
   60 0.9998 0.0484
  600 1.0000 0.3679
1.21
496 0.14545 0.14885
```

One second is enough to keep 99 percent of the load away from the database. Sixty seconds save one percent more, and there are 60 times as many stale answers.

### Rules

- A change at exactly the time of a miss is in the copy already. One at exactly the time of a hit makes this hit stale.
- Both rates are greater than 0, and `ttl` is at least 0. With a `ttl` of 0, every request is a miss.
- In `count`, two requests can have the same time.
- `limit` is greater than 0 and less than 1. The result of `longest_ttl` must be right to one part in a million.
- `stale_share` must also be exact if changes are very rare. The tests go down to $\mu T = 10^{-9}$.

### Hints

<details>
<summary>Hint 1: look at one cycle</summary>

Time falls into cycles. Each begins with a miss, then come all requests within $T$, and then one waits for the next request. How many requests does a cycle have on average, and how many of them are misses?

</details>

<details>
<summary>Hint 2: how many hits of a cycle are stale?</summary>

A hit comes when the copy has the age $a$. It is stale if there was a change within the last $a$ seconds. The probability that there was none is $e^{-\mu a}$. Then sum over all ages from 0 to $T$, with an integral.

</details>

<details>
<summary>Hint 3: a difference of two numbers that are nearly equal</summary>

If $\mu T$ is tiny, $1 - e^{-\mu T}$ loses its digits, and `math.expm1` helps. What remains is still a difference of two nearly equal numbers. For small values, use the first terms of the series instead.

</details>

## Theory

### The two formulas

A cycle consists of one miss and the hits within the time $T$, on average $\lambda T$ of them. So of $1 + \lambda T$ requests, $\lambda T$ are hits:

$$
\text{hit rate} = \frac{\lambda T}{1 + \lambda T}
$$

A copy of the age $a$ is stale with the probability $1 - e^{-\mu a}$. The hits lie evenly between 0 and $T$, so that the mean number of stale ones in a cycle is

$$
\lambda \int_0^T (1 - e^{-\mu a}) \, da = \lambda \left( T - \frac{1 - e^{-\mu T}}{\mu} \right)
$$

Divided by $1 + \lambda T$, this is the share of stale answers. For small $\mu T$ and large $\lambda T$ it is about $\mu T / 2$: the copy is $T/2$ old on average, and in this time something has changed with the probability $\mu T / 2$.

### Where the bend is

The hit rate is one half at $T = 1/\lambda$, and 99 percent at $T = 99/\lambda$. From there on, there is hardly anything to gain. The share of stale answers goes on growing in proportion to $T$. So for an entry that is asked for often, a short time is enough. For one that is asked for once an hour, a cache with a sensible time to live is of no use at all.

## Explanation

The habit of giving all entries the same 60 seconds, or the same day, misses the point. The two rates belong to the entry. The front page of a newspaper is asked for ten thousand times a second, and one second of life takes the whole load away. For the profile of somebody whom nobody visits, one stores a copy that is never used.

Each answer costs something, and one can put a price on both kinds: a read of the database, and an answer that is out of date. Then there is a best $T$. In practice, one asks the other way round, as in the last function: how much staleness can we live with? An old picture is no harm, and an old price is.

One can also remove the copy when the entry changes. Then nearly nothing is stale, and more has to be programmed, with [a race of its own](db-sql-perf-query-cache): a slow reader can put an old value back after the removal. For this reason, one keeps a time to live as well. It is the last safety net, since it promises that every error heals by itself.

Another thing is not in the model. When the copy of a popular entry expires, a hundred requests notice at the same moment, and all of them go to the database. One lets only the first one through and makes the others wait, or renews the copy a little before its end.

## Afterwards

<details>
<summary>How does the hit rate of a cache depend on its time to live?</summary>

It is $\lambda T / (1 + \lambda T)$, where $\lambda$ is the number of requests per second for the entry. It rises quickly at first and hardly at all once $\lambda T$ is about 100.

</details>

<details>
<summary>About how many answers are stale if a copy lives for the time T?</summary>

If it is asked for often and changes seldom, about $\mu T / 2$, half the expected number of changes during the life of a copy.

</details>

<details>
<summary>Why does one keep a time to live even if copies are removed on every change?</summary>

A removal can get lost, or a slow reader can store an old value after it. The time to live limits how long such an error lasts.

</details>
