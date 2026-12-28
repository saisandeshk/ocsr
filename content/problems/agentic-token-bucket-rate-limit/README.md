---
name: agentic-token-bucket-rate-limit
title: Allowed, or wait this long (token bucket)
tags: [reliability, rate-limiting]
difficulty: Intermediate
---

## Statement

A service allows each customer 2 requests per second on average. A strict rule, at most one every half second, would annoy people: whoever opens a page sends five requests at once and then nothing for a while. A *token bucket* allows both. Tokens drop into a bucket at a steady rate until it is full, and each request takes some out. If there are not enough, it is refused, and is told when to come back.

Write a class `Bucket`.

- `Bucket(rate, burst, clock)`: `rate` tokens come in per second, and the bucket holds at most `burst` of them. In the beginning, it is full. `clock()` gives the time in seconds.
- `take(cost=1)` takes `cost` tokens out and returns `0.0`. If there are fewer, it takes nothing and returns the number of seconds after which there will be enough.

### Example

Five requests at once are allowed, and the sixth is not. After half a second, one token has come in. After a minute, the bucket is full, but not more than that.

```python
now = 0.0
bucket = Bucket(rate=2, burst=5, clock=lambda: now)
print([bucket.take() for _ in range(6)])
now = 0.5
print(bucket.take(), bucket.take())
now = 60.0
print(bucket.take(5), bucket.take(5))
```

```text output
[0.0, 0.0, 0.0, 0.0, 0.0, 0.5]
0.0 0.5
0.0 2.5
```

### Rules

- Tokens come in continuously, also parts of one. After 0.25 seconds at a rate of 2, half a token is there.
- A request that is refused changes nothing, however often it is repeated.
- Whoever comes back after the time that was returned (and a millionth of a second, because of rounding) finds enough tokens, if nobody else has taken any.
- A `cost` that is larger than `burst` can never be paid. It is a `ValueError`.
- `rate`, `burst` and `cost` are larger than 0, and may be decimal numbers. The clock never goes backward.

### Hints

<details>
<summary>Hint 1: nobody has to pour</summary>

No program has to run in the background and add tokens. If you know how many there were at a certain time, you can compute how many there are now. Which two numbers does the bucket have to remember?

</details>

<details>
<summary>Hint 2: how long to wait?</summary>

It is a division: how many tokens are missing, and how many come in per second?

</details>

## Theory

### What the bucket guarantees

Look at any stretch of time of the length $T$. At its beginning there are at most $B$ tokens in the bucket, and $r\,T$ more come in. No more can be taken out, so

$$\text{allowed cost in } T \le B + r\,T$$

Over a second, $B$ dominates, and over an hour, $r\,T$ does. So the two settings can be chosen separately: $r$ is what the service can bear in the long run, and $B$ is how much it can bear at once.

### Computing instead of pouring

If there were $m$ tokens at time $t_0$, and nothing was taken since then, there are now

$$\min(B,\ m + r\,(t - t_0))$$

So two numbers are enough for each customer, and between two requests nothing has to be done. With a million customers of whom most are asleep, that makes the difference.

## Explanation

The order matters: first fill up to now, then limit to `burst`, then take. If the limit is forgotten, a customer who was away for a week has saved up a million requests.

`cost` allows requests to count differently. A search over the whole catalog may cost 10 tokens and a look at one product 1. Services for language models count the tokens of the text in this way, next to the number of requests.

The waiting time belongs into the answer. HTTP has the code 429 (*Too Many Requests*) and the header `Retry-After` for it. The header takes whole seconds, so one rounds up. A client that knows the time does not have to guess with [growing waits](agentic-retry-with-backoff). But if a hundred requests of the same customer are all told 0.5 seconds, they all come back together, and 99 of them are refused again.

If several servers share the limit, the two numbers have to lie in one place, for example in Redis. Reading, computing and writing must then be one step. Otherwise two servers take the same token. Redis runs a small script as one step for this purpose.

A [sliding window](dsa-rate-limiter) answers a different question: at most 100 in any minute. It remembers more, and it allows no burst on top.

## Afterwards

<details>
<summary>What do the two numbers of a token bucket mean?</summary>

The rate is the average that is allowed in the long run. The size of the bucket is how much can come at once.

</details>

<details>
<summary>Why does no background task have to fill the bucket?</summary>

The number of tokens can be computed from the last state and the time that has passed since then.

</details>

<details>
<summary>How much can be allowed within T seconds at most?</summary>

The size of the bucket plus rate times $T$.

</details>
