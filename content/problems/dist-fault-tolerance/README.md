---
name: dist-fault-tolerance
title: How often to save a long training run
tags: [distributed, checkpoints, simulation]
difficulty: Intermediate
---

## Statement

With thousands of GPUs, one of them fails every few hours, and then the whole training stops. It goes on from the last *checkpoint*, and everything since then has to be done again. If one saves often, little is lost in a failure, but the saving itself takes time. How often is best?

Follow one run on paper. It has `work` seconds of computing to do.

- After every `interval` seconds of computing since the last save, or since the start, it stops computing and saves for `save` seconds. When all the work is done, it ends without another save.
- `uptimes` lists how long the program runs, computing and saving, until it fails: first for the first start, then for each start after a failure. After the last number in the list, nothing fails any more.
- After a failure, `restart` seconds pass. Then the program begins again with the work of the last save that was finished, or from the start if there is none.

Write two functions.

- `total_seconds(work, interval, save, restart, uptimes)` returns how long everything takes, from the first start to the end of the work.
- `best_interval(save, mtbf)` returns the interval that is best on average if a failure comes every `mtbf` seconds (*mean time between failures*). Young found the formula for it in 1974, and the first hint leads to it:

$$\tau^* = \sqrt{2 \cdot \text{save} \cdot \text{mtbf}}$$

### Example

100 seconds of work, and failures after 37 seconds and then after another 60. Without any save in time, everything is lost twice.

```python
for interval in (5, 12, 30, 100):
    print(interval, total_seconds(100, interval, 2, 6, [37, 60]))
print(best_interval(2, 50))
```

```text output
5 156
12 141
30 151
100 209
14.142135623730951
```

### Rules

- Whatever ends exactly at the moment of a failure is finished, a save as well as the whole work.
- A failure during a save makes this save useless.
- `restart` seconds are not part of the uptimes. All times are above 0, except `save` and `restart`, which can be 0. `uptimes` can be empty, and is not changed.

### Hints

<details>
<summary>Hint 1: the two costs of an interval</summary>

Per second of computing, saving costs $\text{save} / \tau$. A failure comes every `mtbf` seconds and destroys, on average, half an interval. So this costs $\frac{\tau}{2\,\text{mtbf}}$ per second. For which $\tau$ is the sum smallest?

</details>

<details>
<summary>Hint 2: what one run achieves</summary>

A run repeats the same thing: compute for `interval`, save for `save`. How many such rounds fit completely into its uptime? Only these count.

</details>

<details>
<summary>Hint 3: is it the last run?</summary>

How long would the program need for the work that is left, without any failure? Between $k$ pieces of work, there are $k - 1$ saves. If this time fits into the uptime, it is done.

</details>

## Theory

### Deriving the best interval

The share of the time that is lost is about

$$\frac{C}{\tau} + \frac{\tau}{2M}$$

with $C$ for the time of a save and $M$ for the mean time between failures. The first part falls with $\tau$, and the second grows. Their sum is smallest where both are equal, and $C / \tau = \tau / 2M$ gives $\tau = \sqrt{2CM}$. The loss is then $\sqrt{2C / M}$.

### Real numbers

The report on Llama 3 (2024) counts 419 unexpected interruptions in 54 days on up to 16,384 GPUs, one every 3 hours. If a save took 2 minutes, the best interval would be about 27 minutes, and 15% of the time would be lost. With a save of 5 seconds, it is a good 5 minutes and 3%. So it pays to make saving fast. Large runs copy their state to the memory of the host first, which takes seconds, and write it to disk while the training goes on.

## Explanation

The simulation needs no step for every second. In each run, only whole rounds of `interval + save` count, and `//` says how many there are. The last run is a case of its own, because it needs no save at the end.

The formula has a root in it, and that has a consequence. If the cluster gets four times larger, failures come four times as often, and the best interval is only half as long.

Near the best interval, the curve is flat: an interval that is twice too long costs only a quarter more. So a rough guess of the time between failures is good enough.

## Afterwards

<details>
<summary>A save takes 1 minute, and a failure comes every 8 hours on average. How often should you save?</summary>

About every $\sqrt{2 \cdot 1 \cdot 480} \approx 31$ minutes.

</details>

<details>
<summary>Which two costs does the interval between checkpoints balance?</summary>

The time for saving, which falls with a longer interval, and the work that is lost in a failure, on average half an interval, which grows with it.

</details>

<details>
<summary>What is gained by making a save four times faster?</summary>

One can save twice as often, and the share of lost time halves.

</details>
