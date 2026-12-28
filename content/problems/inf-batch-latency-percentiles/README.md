---
name: inf-batch-latency-percentiles
title: Percentiles that can be added up
tags: [serving, monitoring]
difficulty: Intermediate
---

## Statement

Ten servers each report: "99 % of my requests took less than 200 ms." What is the number for all of them together? Nobody can tell. A mean can be put together from means and counts, and a percentile cannot. And nobody wants to send every single time to one place, a billion a day.

The way out is a *histogram* with fixed boxes. Each server only counts how many of its times fall into each box. Counts can be added up, over servers and over hours. If each box is 5 % wider than the one before it, any percentile that is read off is wrong by at most 5 %, for microseconds as for minutes, and a few hundred boxes are enough.

Write the class `Times(growth=1.05)`:

- `add(seconds)` counts one time, a number above 0, in the box with the number $k = \lceil \log_g(\text{seconds}) \rceil$, where $g$ is `growth`. So box $k$ holds everything above $g^{k-1}$ and up to $g^k$. $k$ can be negative.
- `merge(other)` adds the counts of another `Times` with the same growth to this one.
- `percentile(q)` returns the upper end $g^k$ of the first box at which at least `q` percent of all times have been counted, from the smallest box on.

### Example

A quick server with many requests and a slow one with few. The mean of the two percentiles would be far off.

```python
quick, slow = Times(), Times()
for i in range(9900):
    quick.add(0.010 + 0.000001 * i)
for i in range(100):
    slow.add(1.0 + 0.01 * i)
print([round(t.percentile(99), 3) for t in (quick, slow)])
quick.merge(slow)
print([round(quick.percentile(q), 3) for q in (50, 99, 99.5)])
```

```text output
[0.02, 2.079]
[0.015, 0.02, 1.551]
```

### Rules

- `q` is above 0 and at most 100. Without any time, `percentile` raises a `ValueError`.
- `merge` leaves the other object as it is, and refuses one with another growth with a `ValueError`.
- An object keeps counts only, not the times.

### Hints

<details>
<summary>Hint 1: which box?</summary>

`math.log(x, g)` gives the exponent, and `math.ceil` rounds it up. A dictionary from the box to its count needs no fixed number of boxes. `collections.Counter` is one that starts at 0.

</details>

<details>
<summary>Hint 2: counting up to a share</summary>

Go through the boxes from the smallest to the largest and add up. When have you reached `q` percent? Compare `counted * 100 >= q * total`, so that nothing is divided.

</details>

## Theory

### Why percentiles cannot be averaged

Suppose that one server has 99 quick requests and 1 slow one, and another has 1 of each. The first one's 99th percentile is quick and the second one's is slow. Over all 102 requests, 2 are slow, so the 99th percentile is slow. The mean of the two numbers is neither. How many requests lie behind a percentile is lost in it, and which ones.

Everything that can be written as a sum of parts can be merged: a count, a sum, the largest value, and the content of a box. A percentile is computed from these at the very end.

### Boxes that grow

If all boxes had the same width, say 1 ms, then a time of 0.2 ms would be off by a factor of five, and a minute would need 60,000 boxes. With a growth of 5 %, the error is always 5 % of the value. From a microsecond to an hour is a factor of $3.6 \cdot 10^9$, and $\log_{1.05}$ of this is 451 boxes.

## Explanation

The monitoring systems in use (HdrHistogram, DDSketch, the native histograms of Prometheus) are built on this idea. They differ in how they store the counts.

A dashboard that shows "the average of the p99 of all servers" shows a number without a meaning. It is one of the most common mistakes in this field, because the result looks reasonable.

Why look at such high percentiles at all? A page that needs 50 calls is as slow as the slowest of them. If one call in a hundred is slow, then $1 - 0.99^{50} = 39\,\%$ of the pages are.

## Afterwards

<details>
<summary>Two servers report their 99th percentiles. How do you get the one for both together?</summary>

Not from these two numbers. One needs something that can be added up, such as the counts of a histogram with the same boxes, and reads the percentile from the sum.

</details>

<details>
<summary>Why do the boxes of a histogram of times grow by a constant factor?</summary>

Then the relative error is the same everywhere, for microseconds and for minutes, and a few hundred boxes cover the whole range.

</details>
