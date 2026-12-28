---
name: unsupervised-birch-clustering-feature
title: A heap of points in three numbers (BIRCH)
tags: [clustering, online-learning, numerics]
difficulty: Intermediate
---

## Statement

A billion points come by one at a time, and only a few megabytes are there to remember them. *BIRCH* keeps no points. For each small heap it keeps a summary of three things: the number of its points $n$, their sum $s$, and the sum of their squared lengths $q$. This is enough to know the middle of the heap and how wide it is, and two heaps can be joined without looking at a point:

$$\text{center} = \frac{s}{n}, \qquad \text{radius} = \sqrt{\frac{1}{n} \sum_i \lVert x_i - \text{center} \rVert^2} = \sqrt{\frac{q}{n} - \Big\lVert \frac{s}{n} \Big\rVert^2}$$

A summary is a tuple `(n, s, q)` of an `int`, an array $(D,)$ and a `float`.

- `summary(X)` returns the summary of some points, $(N, D)$, with $N \ge 1$.
- `join(a, b)` returns the summary of both heaps together.
- `radius(a)` returns the radius, as a `float`.
- `birch(X, threshold)` goes through the points in their order and returns a list of summaries. Each point goes to the heap with the nearest center, if this heap *with the point in it* has a radius of at most `threshold`. Otherwise the point begins a new heap at the end of the list.

### Example

Ten thousand points in four heaps, remembered in a handful of summaries. The last lines show what is wrong with the formula. The same fifty numbers are moved away from 0. Is their radius still right to two digits?

```python
rng = np.random.default_rng(0)
X = 20 * rng.integers(0, 2, size=(10_000, 2)) + rng.normal(size=(10_000, 2))
heaps = birch(X, threshold=2.0)
print(len(heaps), "heaps", [n for n, _, _ in heaps])
print(np.array([s / n for n, s, _ in heaps]).round(1).tolist())
x = rng.normal(size=(50, 1))
for away in (0.0, 1e4, 1e8):
    print(away, abs(radius(summary(x + away)) - x.std()) < 0.01)
```

```text output
4 heaps [2449, 2558, 2432, 2561]
[[20.0, 20.0], [20.0, 0.0], [0.1, 0.0], [-0.0, 20.0]]
0.0 True
10000.0 True
100000000.0 False
```

### Rules

- Keep exactly these three sums, with the weakness that the example shows. How to do better stands in the explanation.
- Of several heaps with equally near centers, the first one is asked. Only the nearest one is asked: if it has no room, no other one is tried.
- Rounding can make the number under the root slightly negative. The radius is 0 then.
- `join` returns a new summary and leaves both others as they are. `X` is not changed.

### Hints

<details>
<summary>Hint 1: one point is a heap</summary>

`summary(x[None])` is the summary of a single point. With `join` and `radius`, the test whether it fits is one line.

</details>

<details>
<summary>Hint 2: the squared length of the center</summary>

`s / n` is an array. What you need is the sum of the squares of its entries.

</details>

## Theory

### Why three numbers are enough

Multiply out the squared distances to the center $c = s/n$:

$$\sum_i \lVert x_i - c \rVert^2 = \sum_i \lVert x_i \rVert^2 - 2\, c \cdot \sum_i x_i + n \lVert c \rVert^2 = q - n \lVert c \rVert^2$$

because $\sum_i x_i = n c$. The points have disappeared from the formula. And each of the three numbers is a sum over the points. The sum over two heaps together is the sum of the sums. So summaries can be computed on a hundred machines and added up.

### What rounding does

A float has about 16 digits. For points around $10^8$, $q/n$ and $\lVert c \rVert^2$ are both around $10^{16}$, and their difference is around 1. That is the last digit that there is: neighboring floats of this size are 2 apart. So the radius of the fifty numbers comes out as 0, as 1.41 or as 2, but never as the 0.97 that is right.

## Explanation

The points of the example fit into a few summaries, whatever their number is. For the real clustering one then runs k-means or another method on the *centers*, weighted by $n$. The order matters: another order of the points gives other heaps. That is acceptable, since they are only a preparation.

The real method keeps the summaries in a tree, so that the nearest heap is found without looking at all of them. When the memory is full, it raises the threshold and puts the summaries themselves through the same procedure once more, which works because summaries can be joined.

The last radius of the example is wrong by a lot, and nothing warns. `Birch` in scikit-learn stores the same sums. The remedy is to store other things: the number, the *mean*, and the sum of squared distances *to the mean*. These can be joined, too, with a formula that has no difference of large numbers in it. Or one moves the data to 0 beforehand. The same accident waits wherever a variance is computed as "mean of the squares minus square of the mean".

## Afterwards

<details>
<summary>Which three things does BIRCH remember for a heap, and what can be computed from them?</summary>

The number of points, their sum, and the sum of their squared lengths. From these follow the center and the radius.

</details>

<details>
<summary>Why can two such summaries be joined without the points?</summary>

All three are sums over the points, so one adds them.

</details>

<details>
<summary>When is "mean of the squares minus square of the mean" a bad formula for a variance?</summary>

When the numbers lie far from 0 compared to their spread. Two huge, nearly equal numbers are subtracted, and the correct digits cancel.

</details>
