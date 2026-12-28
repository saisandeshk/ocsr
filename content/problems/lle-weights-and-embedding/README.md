---
name: lle-weights-and-embedding
title: Describe each point by its neighbors (locally linear embedding)
tags: [dimensionality-reduction, linear-algebra]
difficulty: Mastery
---

## Statement

"I stand halfway between Anna and Ben." This sentence stays true if the whole group is moved, turned, or enlarged. *Locally linear embedding* (LLE) collects such a sentence for each point of a bent sheet, and then looks for points in few dimensions for which all sentences are still true.

**The sentences.** Point $i$ is written as a mix of its $k$ nearest neighbors, $x_i \approx \sum_j w_{ij} x_j$, with weights that add up to 1. For one point, let $Z$, $(k, D)$, be the arrows from the point to its neighbors, and $G = Z Z^\top$. Solve

$$\big(G + \rho \cdot \text{trace}(G) \cdot I\big)\, w = \mathbf{1}$$

and divide $w$ by its sum. $\rho$ is a small number that is needed when there are more neighbors than columns.

**The map.** With all weights in a table $W$, look for points $y$ for which $\sum_i \lVert y_i - \sum_j w_{ij} y_j \rVert^2$ is as small as possible. The solution are eigenvectors of $M = (I - W)^\top (I - W)$, those with the smallest eigenvalues. The very first one is constant and says nothing. The next ones are the coordinates.

- `lle_weights(X, k, reg=1e-3)` returns $W$, $(N, N)$, with 0 where $j$ is not a neighbor of $i$. `reg` is $\rho$, and `X` is $(N, D)$.
- `lle_embedding(W, dims)` returns the eigenvectors number 2 to $\text{dims} + 1$ as columns, $(N, \text{dims})$.

### Example

A point between two others. Then the spiral of [Isomap](manifold-isomap): the first coordinate should follow the way along it.

```python
W = lle_weights(np.array([[0.0, 0.0], [1.0, 0.0], [4.0, 0.0]]), 2)
print(W.round(2))
t = np.linspace(1.5 * np.pi, 5 * np.pi, 120)
X = np.column_stack([t * np.cos(t), t * np.sin(t)])
along = np.append(0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1)))
for k in (2, 4, 10):
    y = lle_embedding(lle_weights(X, k), 1)[:, 0]
    print(k, abs(np.corrcoef(y, along)[0, 1]).round(2))
```

```text output
[[ 0.    1.33 -0.33]
 [ 0.75  0.    0.25]
 [-2.83  3.83  0.  ]]
2 1.0
4 1.0
10 0.18
```

The point at 0 lies outside of its neighbors, so one of its weights is negative. The sentence is still true.

### Rules

- A point is not its own neighbor. Among points at the same distance, those with the smaller number come first. $1 \le k < N$, and no two points are the same.
- An eigenvector and its negative are equally good. The tests do not look at signs.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one point after the other</summary>

A loop over the points is fine. For each, find the numbers of its neighbors, build $Z$ and $G$, and solve a system with `np.linalg.solve` and a right side of ones.

</details>

<details>
<summary>Hint 2: what "add up to 1" is good for</summary>

If the weights add up to 1, then $x_i - \sum_j w_{ij} x_j = -\sum_j w_{ij} (x_j - x_i)$. Only the arrows to the neighbors matter, so moving all points changes nothing.

</details>

## Theory

### Where the system comes from

We want the shortest $\sum_j w_j z_j = Z^\top w$ with $\sum_j w_j = 1$. Its squared length is $w^\top G w$. With a multiplier $\mu$ for the condition, the slope is 0 where $2 G w = \mu \mathbf{1}$. The size of $\mu$ only scales $w$, so one solves with $\mathbf{1}$ and divides by the sum afterwards.

With more neighbors than columns, there are many perfect mixes, and $G$ cannot be inverted. The addition to the diagonal picks the one with small, evenly spread weights.

### Why the first vector is thrown away

Each row of $W$ adds up to 1. So for $y = (1, 1, \dots, 1)$, every point is exactly the mix of its neighbors, and the error is 0. All points in the same place: every sentence is true, and the map is useless. The other eigenvectors are at a right angle to it, so their entries add up to 0. And they have the length 1, which forbids shrinking everything to a point.

## Explanation

No long distance appears anywhere. The method knows only neighborhoods, and the eigenvectors put them together like the pieces of a puzzle. So it does not need the search for shortest ways, and a wrong neighbor does less damage than in Isomap. But if the neighbors come from two layers of the spiral, the sentences are wrong there, as with 10 neighbors in the example.

The result has no scale. The eigenvectors have the length 1, so the map says nothing about how long the spiral is, and it may be squeezed at some places.

The eigenvalues are tiny: for the spiral, the second one is $10^{-9}$, and it must be told apart from the 0 of the first one. With several thousand points, rounding begins to matter. `LocallyLinearEmbedding` in scikit-learn takes the same $\rho = 10^{-3}$ and offers versions that are more stable.

The regularization is not a detail. Without it, the program crashes or returns huge weights as soon as $k > D$. With a large one, all weights go to $1/k$, and the sentences say only "I am somewhere among these".

## Afterwards

<details>
<summary>What does LLE keep when it goes to fewer dimensions?</summary>

How each point is mixed from its nearest neighbors. These weights do not change when the points are moved, turned or enlarged.

</details>

<details>
<summary>Why is the first eigenvector left out?</summary>

It is constant: all points in one place fulfill every condition, and the map would say nothing.

</details>

<details>
<summary>Why is something added to the diagonal when the weights are computed?</summary>

With more neighbors than columns there are many perfect mixes, and the system has no single solution.

</details>
