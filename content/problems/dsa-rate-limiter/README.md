---
name: dsa-rate-limiter
title: At most 100 in any minute (sliding window)
tags: [rate-limiting, queues]
difficulty: Intermediate
---

## Statement

A login page allows 5 tries per minute for each name, so that nobody can guess passwords. The first idea is a counter that starts at 0 with every new minute. But then someone tries 5 times at 11:59:58 and 5 times at 12:00:01. That is ten tries in three seconds, and the counter has seen nothing wrong. The rule should hold for *any* 60 seconds, wherever they begin.

Write a class `Limiter`.

- `Limiter(limit, seconds, clock)`: each user may make at most `limit` requests within any stretch of `seconds` seconds. `clock()` gives the time.
- `allow(user)` returns `True` if the request is allowed now, and `False` if not.

### Example

Three requests in ten seconds are allowed. A counter that starts again at second 10 would let the ones at 11 and 12 through, and there would be five within five seconds.

```python
now = 0
limiter = Limiter(limit=3, seconds=10, clock=lambda: now)
for now in [7, 8, 9, 11, 12, 17, 18]:
    print(now, limiter.allow("ana"))
```

```text output
7 True
8 True
9 True
11 False
12 False
17 True
18 True
```

### Rules

- Only requests that were allowed count. Refused ones are forgotten at once.
- A request at time $t$ counts as long as it is before $t + \text{seconds}$. At exactly this time, it no longer counts.
- Each user has a limit of their own. A user is anything that fits into a dictionary.
- `limit` can be large. A call does not go through all requests that it remembers.
- The clock never goes backward, but several requests can come at the same time.

### Hints

<details>
<summary>Hint 1: which ones still count?</summary>

Remember the times of the allowed requests, for each user. They come in the right order by themselves. At which end do the ones stand that no longer count?

</details>

<details>
<summary>Hint 2: take out at the front, add at the back</summary>

A `deque` from `collections` does both in one step, whatever its length is.

</details>

## Theory

### Why no window is ever too full

Suppose that a stretch of time had more than `limit` allowed requests. Look at the last one of them. When it came, all the others were less than `seconds` old, so at least `limit` were still in the queue. Then it would have been refused. So there is no such stretch.

This holds for every beginning. With the counter that starts again each minute, it only holds for the minutes of the clock. Around the change of the minute, up to twice the limit can come through.

### What it costs

Every allowed request enters the queue once and leaves it once. On average, a call has a constant amount of work, even though one call may have to take out many at a time.

The price is memory: up to `limit` times per user. With a million users and a limit of 100, there can be 100 million of them.

## Explanation

If refused requests counted too, a user who keeps trying would never get in again, although the limit has long been free. Sometimes this is wanted, for example against attacks. Then it has to be said.

For large limits there is a cheaper version that is nearly right. It has two counters per user, one for the current minute of the clock and one for the previous one. If the current minute is a quarter over, three quarters of the last 60 seconds lie in the previous one. So one estimates

$$\text{current} + 0.75 \cdot \text{previous}$$

and compares it with the limit. This assumes that the requests of the previous minute were spread evenly. Cloudflare uses this version, and reported that it decided wrongly for 0.003 % of 400 million requests.

Users who never come back leave an empty or outdated queue behind. A service that runs for months has to clean them up. In Redis, one lets the entry of a user [expire](dsa-kv-store) by itself.

A [token bucket](agentic-token-bucket-rate-limit) needs only two numbers per user as well, but it allows something else: a burst, and the steady rate on top of it. For "at most 5 passwords in any minute", the window is the right rule.

## Afterwards

<details>
<summary>What is wrong with a counter that starts at 0 every minute?</summary>

Around the change of the minute, twice the limit can come through within a short time.

</details>

<details>
<summary>How does a sliding window with a queue work?</summary>

It keeps the times of the allowed requests, takes out the ones that are too old at the front, and allows a new one if fewer than the limit are left.

</details>

<details>
<summary>How can one save the memory for all the times?</summary>

With two counters, for the current and the previous window. The previous one counts for the share of it that still lies in the last 60 seconds.

</details>
