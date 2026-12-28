---
name: production-ml-data-drift-psi
title: How far has a column moved? (PSI)
tags: [monitoring, drift]
difficulty: Intermediate
---

## Statement

A model was trained on last year's trips. Are this hour's trips still like those? A common measure for one column is the *population stability index*. Divide the training values into ten bins with a tenth of them in each. Count which share $q_k$ of the new values falls into each bin, and compare it with the share $p_k$ from training:

$$\text{PSI} = \sum_k (q_k - p_k) \ln \frac{q_k}{p_k}$$

It is 0 if all shares agree. Many teams sound an alarm above 0.2, whatever the size of the window. But 50 trips never fall evenly into ten bins, even if nothing has changed. So one should ask first how large the PSI gets *by chance alone*.

Write

- `psi(reference, live, bins=10)`: the PSI of two arrays of numbers.
- `chance_limit(reference, rows, rng, runs=200, bins=10)`: draw `rows` values from `reference`, with putting back, and take their PSI. Do this `runs` times, and return the value below which 95 % of the results lie.

### Example

The limit for a window of 50 rows is more than 20 times the one for a window of 1,000.

```python
rng = np.random.default_rng(0)
reference = rng.normal(10, 2, 20_000)
same, moved = rng.normal(10, 2, 50), rng.normal(11, 2, 1000)
print(round(psi(reference, same), 3), round(psi(reference, moved), 3))
print([round(chance_limit(reference, rows, rng), 3) for rows in (50, 1000)])
```

```text output
0.19 0.222
[0.337, 0.015]
```

### Rules

- The inner edges of the bins are the quantiles of `reference` at $1/B, 2/B, \ldots$ for $B$ bins, as `np.quantile` gives them. The first and the last bin are open to the outside, so every new value falls into one.
- A value that lies exactly on an edge belongs to the bin above it.
- Shares: count half a row extra in each bin, so that no share is 0. For counts $c_k$ and $B$ bins, the share is $(c_k + 0.5) / (\sum c + 0.5 B)$. This holds for both sides.
- For the draws, use `rng.choice(reference, rows)`. The limit is `np.quantile(results, 0.95)`.

### Hints

<details>
<summary>Hint 1: from values to bins</summary>

`np.searchsorted(edges, values, side="right")` says for each value how many of the sorted inner edges are not above it. That is the number of its bin.

</details>

<details>
<summary>Hint 2: counting</summary>

`np.bincount` counts the bin numbers. With `minlength`, empty bins at the end are not lost.

</details>

## Theory

### What the sum measures

For each bin, the first factor says by how much the share has changed, and the second by which ratio. Both have the same sign, so no term is negative. Written differently, it is the sum of two Kullback–Leibler divergences, one in each direction:

$$\text{PSI} = \sum_k q_k \ln\frac{q_k}{p_k} + \sum_k p_k \ln\frac{p_k}{q_k}$$

### How much is chance?

If nothing has changed, the count in each bin still wobbles. A calculation with small deviations shows that the PSI is then about

$$(B - 1)\left(\frac1n + \frac1m\right)$$

on average, for $n$ and $m$ values on both sides. With ten bins and 50 new rows, that is 0.18. So the rule "alarm above 0.2" would sound at every third quiet window of this size, and it would miss a real change of 0.05 in a window of 10,000.

## Explanation

Equal shares per bin, instead of equal widths, put the bins where the data is. The half row in each bin keeps the logarithm finite. Without it, a single empty bin would make the result infinite.

`chance_limit` needs no formula for the noise. It asks the reference itself. The price is that 5 % of the quiet windows are still above the limit. For forty columns, that makes two false alarms in each window. So one takes a stricter limit, or one that looks at all windows together.

A column that has moved is a reason to look. It does not prove that the model is worse. Only labels can say that.

## Afterwards

<details>
<summary>Why is a fixed limit such as 0.2 for the PSI a bad idea?</summary>

The PSI is above 0 by chance alone, and the more so the smaller the window is. The limit has to fit the number of rows. One can find it by drawing windows from the reference itself.

</details>

<details>
<summary>An input column has drifted. Is the model worse now?</summary>

Not necessarily. The model may be as good for the new values as for the old ones. Only labels show whether its errors have grown.

</details>
