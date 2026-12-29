---
name: sys-accept-queue
title: Why some requests take exactly one second more (the accept queue)
tags: [networks, queues, simulation]
difficulty: Intermediate
---

## Statement

A server answers in 10 milliseconds, and it has nothing to do most of the time. Still a few clients wait for one second, or for three. These round numbers do not come from the server. They come from the clients, whose first attempt to connect fell on the floor.

When a client connects, the kernel puts the connection into a queue, and the server takes it out with `accept`. The queue has a fixed length, the *backlog*. If it is full, the attempt is dropped without an answer. The client believes that its packet was lost, and tries again: 1 second later, then 2 seconds after that, then 4, 8, and so on.

Write `serve(arrivals, service, workers, backlog, retries=6)`. Client `i` makes its first attempt at the time `arrivals[i]`, and its request takes `service[i]` of the time of one worker. All times are whole numbers of milliseconds.

- If a worker is free, it takes the client at once.
- Otherwise the client goes into the queue, if fewer than `backlog` clients are in it.
- Otherwise the attempt is dropped. After it, the client waits 1000, 2000, 4000, … ms before the next one, for at most `retries` further attempts. Then it gives up.
- A worker that is done takes the client that has been in the queue the longest.

The result is a list with the time that each client needed, from its first attempt until its request was done, or `None` if it gave up.

### Example

A burst of 200 clients within 200 ms, and four workers with 10 ms per request. Half a second would be enough for all of them.

```python
arrivals, service = list(range(200)), [10] * 200
for backlog in (128, 32, 8):
    times = sorted(serve(arrivals, service, workers=4, backlog=backlog))
    late = [t for t in times if t >= 1000]
    print(backlog, "median", times[100], "worst", times[-1], "late", len(late))
```

```text output
128 median 160 worst 304 late 0
32 median 90 worst 1080 late 88
8 median 1020 worst 3010 late 112
```

### Rules

- If several things happen at the same moment, workers that finish come first and take the next clients from the queue. Then the attempts follow, the one with the smallest client number first.
- A client that waits in the queue does not leave it.
- `arrivals` need not be sorted. `workers` is at least 1, `backlog` can be 0, and `service[i]` is at least 1.
- A client that gives up uses no time of a worker.

### Hints

<details>
<summary>Hint 1: which moments matter?</summary>

Between two attempts nothing happens except that workers finish and take clients from the queue. So go from attempt to attempt, and catch up with the workers first. Which data structure gives you the next attempt, if new ones are added all the time?

</details>

<details>
<summary>Hint 2: what to know about the workers</summary>

It does not matter which worker is which. A heap with the times at which they are free again is enough. A client from the queue starts when a worker becomes free, not at the moment at which you look.

</details>

## Explanation

The server never sees the clients that were dropped. Its own log says 10 ms for each request, and its processor is idle while they wait. Only the client knows how long it took. In a plot of all response times such a problem shows as peaks at 1 and 3 seconds, and whoever has seen them once recognizes them at once.

A second effect makes it worse. Clients that were dropped in the same moment come back in the same moment. The burst returns after a second, with the clients that did not fit, and some of them are dropped again. This is why programs that repeat requests should add a random part to the waiting time.

A longer queue helps against a burst. It does not help if more clients come than the workers can serve in the long run. Then each queue fills up, and a long one only makes everyone wait longer. The right answer is more workers, or a quick refusal.

On Linux the length is the smaller one of the argument of `listen` and the value in `/proc/sys/net/core/somaxconn`. `ss -lt` shows for a listening socket how many are waiting and how many places there are. The first waiting time of one second is a fixed value in the kernel. A server can be told to refuse connections instead of dropping them, and then the client gets an error at once.

## Afterwards

<details>
<summary>What does it mean if a few requests take a little more than one or three seconds?</summary>

The first attempt to connect was dropped, often because the accept queue was full. The client repeated it after 1 second, and once more 2 seconds later.

</details>

<details>
<summary>When does a longer accept queue help, and when does it not?</summary>

It helps against short bursts. If more work arrives than the server can do over a longer time, the queue is always full, and a longer one only adds waiting.

</details>

<details>
<summary>Why does the log of the server not show the problem?</summary>

The dropped attempts never reach the server program. It measures from `accept` on.

</details>
