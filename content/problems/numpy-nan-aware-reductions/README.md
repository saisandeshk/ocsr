---
name: numpy-nan-aware-reductions
title: Mean and spread of data that never lie in memory together (and have gaps)
tags: [numpy, statistics, streaming]
difficulty: Intermediate
---

## Statement

Before a training, one needs the mean and the standard deviation of each column, for a billion rows that do not fit into memory. One reads them in pieces. The mean of the means of all pieces is wrong as soon as the pieces have different numbers of values, and they have, since there are gaps. For the standard deviation, one does not even know what to average.

It can be done with three numbers for each column: how many values there are, $n$, their mean $m$, and the sum of their squared distances from it, $S = \sum (x_i - m)^2$. Two such summaries can be merged into that of both pieces together, without any look at the data. With $\delta = m_b - m_a$:

$$n = n_a + n_b, \qquad m = m_a + \delta\, \frac{n_b}{n}, \qquad S = S_a + S_b + \delta^2\, \frac{n_a n_b}{n}$$

Write three functions.

- `summary(X)` returns the triple $(n, m, S)$ for a piece of shape $(N, D)$, three arrays of shape $(D,)$, one entry for each column. `nan` marks a gap and is left out. In a column without any value, all three are 0.
- `merge(a, b)` returns the summary of two pieces together from their summaries.
- `spread(s)` returns the standard deviation of each column, $\sqrt{S / n}$, and `nan` where there are no values.

### Example

```python
rng = np.random.default_rng(0)
X = rng.normal([5, 1e9], [2, 1], size=(100_000, 2))
X[:60_000, 0][rng.random(60_000) < 0.9] = np.nan
pieces = np.array_split(X, 7)

total = summary(pieces[0])
for piece in pieces[1:]:
    total = merge(total, summary(piece))
print("merged: ", total[1].round(3).tolist(), spread(total).round(3))
print("at once:", np.nanmean(X, axis=0).round(3).tolist(),
      np.nanstd(X, axis=0).round(3))

x = X[:, 1]
print("squares:", np.mean(x**2) - np.mean(x) ** 2)
```

```text output
merged:  [5.001, 999999999.998] [2.002 1.   ]
at once: [5.001, 999999999.998] [2.002 1.   ]
squares: 256.0
```

### Rules

- No warnings from NumPy, also for columns without values.
- The order in which pieces are merged makes no difference beyond rounding. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: gaps that count as nothing</summary>

`there = ~np.isnan(X)` counts with `there.sum(axis=0)`. `np.where(there, X, 0)` can be added up. For the mean, one divides by the count, or by 1 if it is 0.

</details>

<details>
<summary>Hint 2: an empty piece</summary>

If $n_a = n_b = 0$, the formulas divide 0 by 0. `np.maximum(n, 1)` as the divisor helps, since everything above the line is 0 then.

</details>

## Theory

### Where the last term comes from

Around its own mean, the piece $a$ has the sum $S_a$. Around the common mean $m$, each of its values is further away, and its sum is $S_a + n_a (m_a - m)^2$. The same holds for $b$. If one puts in $m$, both additions together are $\delta^2 n_a n_b / n$. So the spread of everything is the spread inside the pieces plus that of the pieces among each other.

### Why not add up the squares?

There is a shorter formula, the mean of the squares minus the square of the mean. In the example, the second column lies around a billion, with a spread of 1. Its squares are around $10^{18}$, and a float has 16 digits. The difference of two such numbers should be 1, and the digits for that are gone. The result can be anything, and even negative. The distances from the mean are small, and so nothing is lost.

## Explanation

If the pieces are single values, `merge` becomes the well-known method of Welford from 1962: one value after the other, and never more than three numbers in memory. With large pieces, NumPy does most of the work, and that is a hundred times faster.

Since the order does not matter, the pieces can be spread over many machines, and the summaries merged in a tree. Every system for large data has this pattern: a small summary for each part, and a function that merges two of them. Counting, the largest value and the ten largest work in the same way. The median does not: there is no small summary from which one could calculate it exactly.

[Batch norm](dl-training-batchnorm) on several GPUs needs the same formula, if the mean of the whole batch is wanted and each GPU has only a part of it.

## Afterwards

<details>
<summary>How do you calculate a standard deviation if the data come in pieces?</summary>

For each piece, keep the number of values, the mean, and the sum of squared distances from the mean. Two such triples can be merged into one.

</details>

<details>
<summary>What is wrong with "mean of the squares minus square of the mean"?</summary>

If the values are large and their spread small, two nearly equal large numbers are subtracted, and all digits that count are lost.

</details>
