---
name: inf-price-latency-under-slo
title: Up at once, down slowly
tags: [serving, simulation]
difficulty: Intermediate
---

## Statement

At noon, a service needs eight servers, and at night one. An *autoscaler* looks at the load every minute and sets the number of servers. The first rule that comes to mind, "as many as this minute needs", has two faults. A new server is ready only after some time, so everything breaks at the first rise. And a load that goes up and down makes it stop and start servers all day.

The usual rule has two parts. It runs the servers with some room to spare, at a target share of what they can do. And it goes up at once, but down only when *all* of the last minutes needed fewer.

Write `servers(load, each, target, patience, least=1)`:

- `load[t]` are the requests per second in minute $t$, and `each` what one server can do per second.
- In minute $t$, the need is $\lceil \text{load}_t / (\text{each} \cdot \text{target}) \rceil$, but at least `least`.
- The number of servers in minute $t$ is the *largest* need of the last `patience` minutes, minute $t$ included. At the beginning, there are fewer minutes to look at.

Return the numbers as an integer array.

### Example

A load that swings, with a short peak.

```python
load = np.array([90, 60, 95, 60, 90, 300, 90, 60, 90, 60, 60, 60, 60])
quick = servers(load, each=50, target=0.7, patience=1)
calm = servers(load, each=50, target=0.7, patience=4)
for name, n in (("quick", quick), ("calm", calm)):
    print(name, n, np.count_nonzero(np.diff(n)), "changes")
```

```text output
quick [3 2 3 2 3 9 3 2 3 2 2 2 2] 9 changes
calm [3 3 3 3 3 9 9 9 9 3 3 3 2] 3 changes
```

### Rules

- `load` is a one-dimensional array, `target` lies above 0 and at most at 1, and `patience` is at least 1.
- If the load is exactly what $n$ servers do at their target, $n$ is enough. Beware of rounding: allow a relative tolerance of $10^{-9}$ before you round up.
- The number of steps must not grow with `patience`: a window of a day (1,440 minutes) over a year has to run in a moment.

### Hints

<details>
<summary>Hint 1: a maximum that moves along</summary>

The windows of two neighboring minutes share all but one value at each end. Which earlier needs can be forgotten as soon as a new, larger one comes in?

</details>

<details>
<summary>Hint 2: a queue that falls</summary>

Keep a queue of minutes whose needs get smaller from the front to the back. A new need throws out all smaller ones at the back. The front leaves when it is too old. The largest need of the window is always at the front.

</details>

## Theory

### Why not run them at 100 %?

Requests do not come evenly. If a server is busy 95 % of the time, a small group of requests that come together has to wait for a long time. For the simplest kind of queue, the mean time in the system is $\frac{1}{1 - \rho}$ times the pure working time, for a share $\rho$ that is in use: 3.3 times at 70 %, and 20 times at 95 %. The room to spare also carries the load during the minutes that a new server needs to load its model.

### Why down is slower than up

The two mistakes do not cost the same. One server too few means errors for users, and one too many means a few cents. So the rule believes a rise at once, and a fall only after some minutes. With servers that take five minutes to load a large model, a patience of about ten is common: longer than it takes to undo the mistake.

## Explanation

The largest value in a sliding window is a classic. Each minute goes into the queue once and leaves it once, so there are about $2T$ steps, however long the window is.

`math.ceil(105 / 35.0)` is 3, but $50 \cdot 0.7$ is 35.0 only by luck, and other products are off in the last digit. Without the tolerance, a load that fits exactly gets one server too many.

This is what the autoscaler of Kubernetes does, with a "stabilization window" of 300 seconds for going down. For models with many visitors at known hours, one adds a plan: start the servers before nine o'clock.

## Afterwards

<details>
<summary>Why does an autoscaler go up at once and down only after a while?</summary>

One server too few hurts users, and one too many costs a little. And a load that swings would otherwise start and stop servers all the time.

</details>

<details>
<summary>Why does one plan servers for 70 % of what they can do?</summary>

Requests come in groups, and close to 100 % the waiting time explodes. The rest is also the reserve for the time until a new server is ready.

</details>
