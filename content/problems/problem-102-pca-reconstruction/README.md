---
name: problem-102-pca-reconstruction
title: What cannot be rebuilt is strange (PCA)
tags: [pca, anomaly-detection, linear-algebra]
difficulty: Intermediate
---

## Statement

A machine has 50 sensors, but they do not move freely: temperature, pressure and speed go up and down together. A few directions are enough to describe every normal state. If a new state cannot be rebuilt from these directions, something about the machine has changed, even if every sensor for itself shows a usual number.

[PCA](unsupervised-pca-projection) finds the directions. You use them to rebuild points, and to measure what is missing.

- `normal_directions(X, k)` returns the pair `(mean, V)` for the rows of `X`, `(N, d)`: the mean `(d,)`, and the `k` directions in which the rows spread most as the columns of `V`, `(d, k)`. They have the length 1 and are at right angles to each other.
- `rebuild(X, mean, V)` describes each row by its `k` coordinates along the directions and makes a full row of them again, `(N, d)`.
- `strangeness(X, mean, V)` returns the squared distance between each row and its rebuilt version, `(N,)`.

### Example

In normal states, both sensors show nearly the same. The state (2, -1) is closer to the mean than the state (3, 3), and far stranger.

```python
rng = np.random.default_rng(0)
t = rng.normal(0, 2, size=200)
X = np.column_stack([t, t]) + rng.normal(0, 0.1, size=(200, 2))
mean, V = normal_directions(X, k=1)
new = np.array([[3.0, 3.0], [2.0, -1.0]])
print(rebuild(new, mean, V).round(2))
print(strangeness(new, mean, V).round(2))
```

```text output
[[2.98 3.02]
 [0.48 0.5 ]]
[0.   4.55]
```

### Rules

- New rows are compared with the mean of the old ones, the `mean` that is passed in.
- The sign of a direction is free: `V` and `-V` are both right. Tests do not depend on it.
- `k` lies between 1 and the smaller one of `N` and `d`.

### Hints

<details>
<summary>Hint 1: which decomposition</summary>

`np.linalg.svd(A, full_matrices=False)` returns `U, s, Vt`, with the largest value of `s` first. In what do the directions stand, the rows or the columns of `Vt`? And what has to happen to `X` before?

</details>

<details>
<summary>Hint 2: there and back</summary>

The coordinate along a direction is a dot product. How do you get from `(N, d)` to `(N, k)` with `V`, and how back? What was subtracted at the start and is missing at the end?

</details>

## Explanation

`(X - mean) @ V` are the `k` coordinates, and `@ V.T + mean` leads back. Both products together, $V V^\top$, are a projection: it keeps everything along the directions and removes the rest. The rest is what `strangeness` measures.

New rows are treated with the old mean and the old directions. If you compute the mean of the new rows instead, a shift of all sensors goes unnoticed, and that is a typical damage.

Over the rows that the directions were made from, the strangeness adds up to the squares of the singular values that were left out. So `s` tells you beforehand how much is lost with `k` directions. The number of directions needs care: with too many, the strange states can be rebuilt as well.

A limit for alarms comes from normal states that were *not* used for the directions, for example the value that 99% of them stay below.

An autoencoder is the same idea with a curved surface in place of a flat one: a network squeezes each row through a narrow layer and rebuilds it. With one linear layer on each side and the squared error, it finds the same plane as PCA.

This score has a blind spot: a state that lies very far out *along* a normal direction is rebuilt perfectly. The [distance in units of spread](problem-97-gaussian-log-likelihood) notices it.

## Afterwards

<details>
<summary>How can PCA find strange rows?</summary>

Describe each row by a few directions that were learned from normal rows, rebuild it, and measure what is missing. Normal rows are rebuilt well.

</details>

<details>
<summary>Which strange rows does this miss?</summary>

Those that are far out along a normal direction. They are rebuilt perfectly.

</details>
