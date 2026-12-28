---
name: production-inference-compare-batching-strategies
title: The queue makes the batch
tags: [serving, simulation]
difficulty: Intermediate
---

## Statement

A model needs 20 ms to get going and 1 ms for each row. One row takes 21 ms, and 32 rows together only 52 ms. So requests should go through in groups. But who waits for the group to fill up? If one takes requests one by one, the queue grows without end when many come. If one waits for 32, a lonely visitor at night waits forever.

There is a simple rule that needs no waiting time and no fixed size: *whenever the worker is free, it takes everybody who is waiting*, up to a limit. At night, that is one request. At noon, the queue has grown during the last call, and the batch is large by itself.

Write `serve(arrivals, start, per_row, most)`. `arrivals` holds the times at which the requests come, sorted. A call with $n$ rows takes `start + n * per_row`. The worker does one call at a time, takes the requests in their order, at most `most` per call, and never waits if somebody is there. Return the pair `(finished, sizes)`: the time at which each request is done, as an array, and the list of the sizes of the batches.

### Example

One request every 10 ms on average, for one minute. Times in milliseconds.

```python
rng = np.random.default_rng(0)
arrivals = np.cumsum(rng.exponential(10, 6000))
for most in (1, 2, 4, 32):
    finished, sizes = serve(arrivals, 20, 1, most)
    wait = finished - arrivals
    print(most, wait.mean().round(), np.quantile(wait, 0.99).round(), max(sizes))
```

```text output
1 32511.0 65080.0 1
2 2715.0 5907.0 2
4 36.0 64.0 4
32 34.0 48.0 8
```

One by one, a request waits for half a minute in the mean, and it gets worse with every hour. With batches, nobody waits long, although no batch was ever larger than 8.

### Rules

- A request that arrives exactly when the worker becomes free is taken at once.
- All requests of a batch are done when the call ends.
- `most` is at least 1. Without any requests, the result is an empty array and an empty list.

### Hints

<details>
<summary>Hint 1: from call to call</summary>

You need two things: the time at which the worker is free, and the number of the next request in the queue. When does the next call begin?

</details>

<details>
<summary>Hint 2: who is there?</summary>

If a call begins at the time `now`, all requests with `arrivals <= now` are there. `np.searchsorted(arrivals, now, side="right")` counts them.

</details>

## Theory

### When is a worker fast enough?

With batches of $n$ rows, the worker does $\frac{n}{a + b n}$ rows per unit of time, where $a$ is the time to get going and $b$ that per row. One by one, that is $1/21$ per millisecond, less than the $1/10$ that come in. The queue grows without end. For $n = 2$, it is $2/22 = 0.09$, still too little. From $n = 3$ on, it is enough: $3/23 = 0.13$.

The most it can ever do is $1/b$, one row per millisecond. Above that, no batch size helps, and one needs a second worker, or has to refuse requests.

### Why it finds its own size

Suppose that a batch had 5 rows. Its call takes 25 ms, and meanwhile 2.5 new requests come in. So the next batch is smaller. After a batch of 1, 2.1 are waiting, so the next one is larger. The size settles where as many come in during a call as go out with it: $n = \lambda (a + b n)$, which gives $n = \frac{\lambda a}{1 - \lambda b} = 2.2$ here. If twice as many requests come, the batches grow to 5 without anybody changing a setting.

## Explanation

The simulation jumps from call to call, not from millisecond to millisecond. That makes it exact, and fast enough to try a hundred settings.

Why have a limit at all? The memory of the card sets one. And a very large batch keeps those waiting who came at its beginning, so the slowest requests get slower.

Servers often add a short wait, such as 5 ms, hoping for more company. Under load, that changes little, because the queue is there anyway. With little load, it makes each request 5 ms slower and saves some electricity. See [how long to wait for company](production-inference-dynamic-windowed-batching).

A language model is another case. Its requests need very different numbers of steps, so a batch would wait for the longest answer. There one lets requests come and go [between the steps](inf-batch-continuous-batching).

## Afterwards

<details>
<summary>Which simple rule makes batches large when many requests come and small when few come?</summary>

Whenever the worker is free, it takes everybody who is waiting, up to a limit. During a long call, more requests gather, and the next batch gets larger.

</details>

<details>
<summary>Why do batches raise the number of requests per second at all?</summary>

Each call has a fixed price, whatever its size. In a batch, many rows share it.

</details>
