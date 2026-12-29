---
name: aos-one-queue
title: Sixteen queues or one? (tail latency)
tags: [operating systems, scheduling, queues, simulation]
difficulty: Mastery
---

## Statement

A server with 16 cores answers some thousands of small requests in a millisecond. The quickest way to get them to the cores: the network card computes a number from the address of the sender and puts the request into the queue of that core. No core ever talks to another one. Many systems that go around the kernel to be fast begin like this.

But one web page asks a hundred servers, and waits for the slowest answer. So what counts is not the mean, but the slowest one of a hundred: the 99th percentile. And there the quickest way turns out to be a bad one. You will measure three:

- Each core has a queue of its own, and finishes one request after the other.
- There is one queue for all, and a core that is free takes the first request in it.
- The same, but a request may run only for a short *piece* of time. If it is not finished then, it goes to the end of the queue.

Write two functions. `arrive`, `(N,)`, holds the times at which the requests come, from the first to the last, and `work`, `(N,)`, how long each one needs a core. Both return the times at which the requests are finished, `(N,)`.

- `own_queues(arrive, work, core)`: `core`, `(N,)`, says for each request into whose queue it is put. The cores have any whole numbers as names.
- `one_queue(arrive, work, cores, piece=np.inf)`: `cores` is the number of cores.

### Example

40,000 requests for 16 cores that are busy for 70% of the time. Nearly all need 1 microsecond, and one of 200 needs 500. How long does it take from the arrival to the end, for the middle one and for the slowest of a hundred?

```python
rng = np.random.default_rng(0)
work = np.where(rng.random(40_000) < 0.995, 1.0, 500.0)
arrive = np.cumsum(rng.exponential(3.495 / (0.7 * 16), size=40_000))
ways = {
    "own queues": own_queues(arrive, work, rng.integers(16, size=40_000)),
    "one queue": one_queue(arrive, work, 16),
    "in pieces": one_queue(arrive, work, 16, piece=5.0),
}
for name, done in ways.items():
    print(name, np.percentile(done - arrive, [50, 99]).round(1))
```

```text output
own queues [ 261.4 2413.7]
one queue [ 1. 37.]
in pieces [1.  2.5]
```

The same cores, the same requests. The slowest of a hundred becomes nearly a thousand times faster.

### Rules

- All cores are free at the beginning. A core that is free takes the next request at once, and moving a request costs no time.
- In `one_queue`, the requests stand in the queue in the order in which they come. If requests are put back at the very moment at which others come, the new ones stand first. If several are put back at the same moment, the one whose last turn began first stands first. Turns that begin at the same moment begin in the order of the queue.
- A request whose rest is not longer than `piece` is finished at the end of its turn, and is not put back.
- `piece` is greater than 0, `work` is greater than 0, and `arrive` never falls. Two requests may come at the same time. There may be none.
- There can be 60,000 turns, as in the example. So do not go through all requests for each turn.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: a queue of one's own needs no queue</summary>

If a core works in the order of arrival, one number for each core is enough: when it will be free. When does the next request begin, and when does it end?

</details>

<details>
<summary>Hint 2: from event to event</summary>

Time does not pass evenly here. It jumps to the next moment at which something happens: the next arrival, or the first end of a turn. For the ends, a heap (`heapq`) has the smallest one ready.

</details>

<details>
<summary>Hint 3: the order within one moment</summary>

At each moment do three things, in this order: let everybody who comes now join the queue, then empty the cores whose turn ends now, then give the free cores new work. A tuple of the end, a counter of the turns, and the request sorts itself in the heap as the rules ask.

</details>

## Theory

### Why one queue is better

With 16 queues, a core can stand idle while three requests wait behind a long one next door. With one queue, this cannot happen: nobody waits as long as any core is free.

How much is it? With random arrivals and exponentially distributed work of the mean 1, a single core that is busy for the part $\rho$ of the time takes on average

$$\frac{1}{1 - \rho}$$

from arrival to end. At $\rho = 0.7$ that is 3.3. Each of the 16 separate queues is such a core. With one queue for all 16, a request finds *all* of them busy only rarely, and the mean is close to 1.

### Why that is not enough

Of 200 requests one is long. If 16 long ones happen to be there together, all cores are taken for up to 500 microseconds, and every short one behind them waits. The mean hardly notices. The slowest of a hundred does.

Pieces solve that. No request holds a core for longer than 5 microseconds at a time, so a short one gets its turn soon, whatever is there. The long ones pay for it: they are put back 99 times. They take somewhat longer, and for something that takes 500 anyway, that matters less.

## Explanation

The simulation jumps from event to event, and at each one the queue and the heap change by one entry. So its cost is that of the turns, times the logarithm of the number of cores, and it does not depend on how much time passes.

`own_queues` shows how far one gets with a formula. If the order is fixed, the end of a request depends only on the one before it: $\max(\text{arrival}, \text{free}) + \text{work}$. As soon as requests are cut into pieces, the order depends on what happens later, and one has to play it through.

Then why does anybody use 16 queues? Because one queue has a price that is missing here: all cores have to fetch their work from the same place in memory, and with requests of a microsecond that is felt. Real systems look for something in between. ZygOS keeps the separate queues and lets an idle core *steal* from the others. Shinjuku has one core that does nothing but hand out work, and interrupts requests after 5 microseconds. Shenango moves whole cores between programs, and decides about it every 5 microseconds.

And if all requests are equally long, cutting them into pieces makes everything worse: ten that begin together also end together, all at the very end. Whether to interrupt depends on how different the requests are.

The same three ways stand in a supermarket: a line at each checkout, a single line for all, and somebody with a full cart who lets others pass.

## Afterwards

<details>
<summary>Why is one queue for all cores better than one for each?</summary>

With separate queues, one core can be idle while requests wait at another one. With a single queue, nobody waits as long as any core is free.

</details>

<details>
<summary>When does it help to interrupt long requests, and when does it hurt?</summary>

It helps if a few requests are much longer than the others: the short ones do not have to wait for them. If all are about equally long, it only delays the end of each.

</details>

<details>
<summary>Why does one look at the 99th percentile of the times, and not at the mean?</summary>

A page often needs answers from many servers and waits for the slowest. With a hundred of them, it is likely that at least one belongs to the slowest hundredth.

</details>
