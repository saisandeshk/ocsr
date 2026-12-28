---
name: distance-minkowski
title: Taxi, bird or chess king?
tags: [math, distance, nearest-neighbors]
difficulty: Beginner
---

## Statement

How far is it to a place 3 blocks east and 4 blocks north? For a bird 5, for a taxi 7. For a king on a chessboard, who may also step diagonally, it is 4. All three are right, and all three are cases of one formula, the *Minkowski distance*:

$$d_p(x, y) = \Big( \sum_i |x_i - y_i|^p \Big)^{1/p}$$

With $p = 1$ it is the taxi, with $p = 2$ the bird. The larger $p$, the more the largest difference decides, and for $p = \infty$ nothing else is left: $d_\infty(x, y) = \max_i |x_i - y_i|$. Which point is the *nearest* one depends on this choice.

Write two functions. `X` is $(N, D)$ with a point in each row, and `q` is $(D,)$.

`distances(X, q, p)` returns the distance of each point to `q`, $(N,)$.

`nearest(X, q, p)` returns the number of the point that is closest to `q`, as an `int`.

### Example

Three points around zero. Taxi, bird and king each go to another one.

```python
X = np.array([[3.0, 3.0], [0.0, 5.0], [3.9, 1.2]])
for p in (1, 2, np.inf):
    print(p, distances(X, np.zeros(2), p).round(2), nearest(X, np.zeros(2), p))
print(distances(X, np.zeros(2), 1000).round(2))
```

```text output
1 [6.  5.  5.1] 1
2 [4.24 5.   4.08] 2
inf [3.  5.  3.9] 0
[3.  5.  3.9]
```

### Rules

- `p` is a number from 1 on, or `np.inf`. For `p` below 1, raise a `ValueError`.
- A large `p` such as 1000 must work. $3^{1000}$ does not fit into a float, and $0.3^{1000}$ is rounded to 0.
- If several points are equally close, return the one with the smallest number.
- `X` and `q` may hold whole numbers, and are not changed.

### Hints

<details>
<summary>Hint 1: large p</summary>

You know how to find [the length of a vector whose squares do not fit](problem-1-compute-a-stable-l2-norm). Does it work for the power 1000 as well?

</details>

<details>
<summary>Hint 2: a point at the distance 0</summary>

If you divide by the largest difference of each row, what happens for a point that *is* `q`?

</details>

## Theory

### Why the largest difference wins

Let $m$ be the largest $|x_i - y_i|$. Pull it out of the sum:

$$d_p = m \Big( \sum_i \Big( \frac{|x_i - y_i|}{m} \Big)^p \Big)^{1/p}$$

Every fraction is at most 1, and at least one of them is 1. So the sum lies between 1 and $D$, and

$$m \;\le\; d_p \;\le\; m \cdot D^{1/p}$$

For $p \to \infty$, $D^{1/p}$ goes to 1, and $d_p$ to $m$. The same line shows how to compute it without overflow.

### Why p must not be below 1

A distance should obey the triangle inequality: a detour is never shorter. Take $p = \frac{1}{2}$ and the points $(0,0)$, $(1,0)$ and $(1,1)$. From the first to the last it is $(1 + 1)^2 = 4$, and with a stop at the second one only $1 + 1 = 2$. That is no distance.

## Explanation

All points at the distance 1 from zero form a circle for $p = 2$. For $p = 1$ it is a square that stands on its corner, and for $p = \infty$ an upright square. The corners for $p = 1$ lie on the axes. That is the reason why a penalty with $p = 1$ sets many weights to exactly 0.

With $p = 1$, a single wild value in one column counts only as much as it is wrong. With $p = 2$, it is squared, and can drown all other columns. For data with outliers, the taxi is often the better judge.

No $p$ helps if one column is in millimeters and another in kilometers. Scale the columns first.

In very many dimensions, all points of random data are nearly equally far from each other, and "nearest" loses its meaning. The smaller the $p$, the later this happens.

## Afterwards

<details>
<summary>What do $p = 1$, $p = 2$ and $p = \infty$ measure?</summary>

The way along the axes, the straight line, and the largest single difference.

</details>

<details>
<summary>Does the nearest neighbor depend on the distance that one uses?</summary>

Yes. A point with one large difference is near for $p = 1$, one with several middling differences for $p = \infty$.

</details>

<details>
<summary>Why is the formula with $p = \frac{1}{2}$ no distance?</summary>

A detour can be shorter than the direct way. The triangle inequality fails.

</details>
