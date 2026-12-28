---
name: perf-loop-unrolling
title: One sum has to wait, eight do not
tags: [performance, processors]
difficulty: Intermediate
---

## Statement

A loop adds up an array: `total += x[i]`. The processor needs 4 cycles for the addition of two decimal numbers, but it can begin two new ones in *every* cycle. So a loop with 1,000 additions could be done in about 500 cycles. It takes 4,000. Each addition needs the total of the one before, so it cannot begin until that one is done, and the processor waits.

The remedy is to keep several sums. With two of them, the first gets the numbers 0, 2, 4, …, and the second 1, 3, 5, …, and at the end the two are added. Then two additions are under way at any time that have nothing to do with each other.

You will count the cycles. Addition $i$ belongs to sum $i \bmod s$. It begins as early as possible, but

- not before the last addition to the same sum is done, which takes `latency` cycles from its beginning,
- and not in a cycle in which `per_cycle` additions have begun already. They begin in the order of $i$.

Write

- `cycles(n, sums, latency, per_cycle)`: the number of cycles until all `n` additions are done. The first ones begin in cycle 0. To add up the sums at the end is not counted.
- `enough(latency, per_cycle)`: the smallest number of sums with which a long loop is as fast as with any larger number.

### Example

A core of today: an addition takes 4 cycles, and two can begin in each.

```python
for sums in (1, 2, 4, 8, 16):
    print(sums, cycles(1000, sums, latency=4, per_cycle=2))
print(enough(latency=4, per_cycle=2))
```

```text output
1 4000
2 2000
4 1001
8 503
16 503
8
```

### Rules

- All arguments are whole numbers from 1 on, but `n` can be 0. Then no cycle passes.
- `n` can be a million. Going through the cycles one by one is not needed.

### Hints

<details>
<summary>Hint 1: when does addition i begin?</summary>

There are two earlier additions that it may have to wait for. Which one is the last addition to the same sum, and which one began `per_cycle` places before it?

</details>

<details>
<summary>Hint 2: how many are under way?</summary>

If `per_cycle` additions begin in each cycle, and each stays under way for `latency` cycles, how many are under way at the same time? Every one of them needs a sum of its own.

</details>

## Theory

### Latency and throughput

*Latency* is how long one result takes, and *throughput* how many can begin in each cycle. They are different things: an oven bakes a loaf in an hour, and still a bakery with a belt gets one out every minute. A chain, in which each step needs the last one, runs at the speed of the latency. Steps that are independent run at the speed of the throughput.

With $s$ sums there are $s$ chains side by side, so the loop takes about

$$\max\left(\frac{n \cdot L}{s},\; \frac{n}{T}\right)$$

cycles, for the latency $L$ and the throughput $T$. Both parts are equal at $s = L \cdot T$. With fewer sums the additions wait for each other, and with more there is nothing left to win.

## Explanation

The two lines of the recurrence are the two reasons to wait: the last addition to the same sum, `sums` places before, and the addition `per_cycle` places before, which took the last free place of an earlier cycle.

A compiler does not do this for decimal numbers on its own, even with `-O3`. $(a + b) + c$ and $a + (b + c)$ can differ in the last digit, and the compiler must not change the result. `-ffast-math` gives it leave. In the assembly of a fast loop you see both tricks together: eight numbers in one instruction, and several registers with sums. NumPy keeps 8 sums in the innermost loop of `np.sum`.

The same number tells how many rows of a matrix product to work on at once ([how much fits into the registers](mlc-register-blocking-intensity)): enough chains to keep the core busy, and no more than there are registers.

## Afterwards

<details>
<summary>Why is a loop with one running total slower than the processor could be?</summary>

Each addition needs the result of the one before, so they run at the speed of the latency. Several can begin in each cycle only if they do not depend on each other.

</details>

<details>
<summary>How many sums does a loop need, to use the processor fully?</summary>

Latency times throughput. That is how many additions are under way at the same time.

</details>
