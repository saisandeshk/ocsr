---
name: data-science-ecdf
title: A curve without any choice (the empirical distribution)
tags: [visualization, statistics]
difficulty: Intermediate
---

## Statement

Two servers answer the same requests. Their medians are equal, and people complain about the second one. A histogram asks for the width of its boxes and a density for that of its bells. There is a curve that needs no choice and leaves nothing out: for each place, the share of the values up to it.

![The share of requests done after so many milliseconds, for two servers, with the largest gap between them](plot.svg)

From this curve one reads answers at once: 90 percent of the requests of server A are done after 150 ms. And two curves can be compared by the largest distance between them, straight up. This is the measure of Kolmogorov and Smirnov.

Write two functions. `x` and `y` have the shapes $(N,)$ and $(M,)$.

- `share_up_to(x, at)` returns, for each place of `at`, $(K,)$, the share of the values of `x` that are smaller than or equal to it.
- `largest_gap(x, y)` returns the pair `(gap, place)`: the largest distance between the two curves, and the place where it is. If it is as large at several places, take the smallest.

### Example

```python
x = np.array([90, 100, 110, 120, 150])
y = np.array([60, 80, 110, 300, 420])
print(np.median(x), np.median(y))
at = np.array([59, 60, 100, 110, 200, 500])
print(share_up_to(x, at))
print(share_up_to(y, at))
print(largest_gap(x, y))
```

```text output
110.0 110.0
[0.  0.  0.4 0.6 1.  1. ]
[0.  0.2 0.4 0.6 0.6 1. ]
(0.4, 80.0)
```

### Rules

- The values can be in any order, and equal ones can occur. `x` and `y` are not changed.
- The number of steps should grow with $(N + K) \log N$ and not with $N \cdot K$.
- The place of the gap is one of the values of `x` or `y`. Distances that differ only by rounding, by less than $10^{-12}$, count as equal.

### Hints

<details>
<summary>Hint 1: how many are smaller or equal?</summary>

In a sorted array, this is the place at which the value would be put in behind its equals. `np.searchsorted` has an argument `side`.

</details>

<details>
<summary>Hint 2: where can the largest gap be?</summary>

Each curve is a staircase, and it changes only at its own values. Between two values that follow each other, both curves are flat, and so is their distance.

</details>

## Theory

### A staircase

At each value, the curve jumps up by $1/N$, or by $k/N$ if the value occurs $k$ times. To the left of all values it is 0, and from the largest one on 1. It contains everything that the sorted data contain: from the curve one can read the values back.

A steep part is a place with many values, a flat one a gap. Two hills in a histogram are two steep parts with a flat one between them.

### What the gap is good for

If both samples came from the same source, the curves would be close to each other, and the gap would be about $1/\sqrt{N}$. A larger one says that something is different, no matter what: the middle, the spread or the ends. The *Kolmogorov-Smirnov test* turns this into a probability. In monitoring, the gap itself is a good alarm: this week's requests against those of last week.

## Explanation

`"right"` is the side that counts equal values as well. With `"left"`, one would get the share that is *smaller*. For values with many equals, such as whole milliseconds, the difference is large.

The curve is the better picture for most comparisons. Three histograms above each other are hard to read, and five of these curves are no problem. People read them less often, so it helps to write the question onto the axis: "share of requests done after so many milliseconds".

The gap is largest in the middle and small at both ends, since all curves begin at 0 and end at 1. For servers, though, the end is what counts: the slowest percent. For this one draws one minus the curve, on a logarithmic scale.

## Afterwards

<details>
<summary>What does an empirical distribution function show, and why is it better than a histogram for comparisons?</summary>

For each place, the share of the values up to it. It needs no choice of widths, shows every value, and several curves can be read in one picture.

</details>

<details>
<summary>What does the Kolmogorov-Smirnov distance measure?</summary>

The largest vertical distance between two such curves. It notices any difference: in the middle, in the spread and at the ends, though at the ends least.

</details>
