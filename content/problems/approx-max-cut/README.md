---
name: approx-max-cut
title: Divide a graph with arrows and a random plane (max cut, Goemans-Williamson)
tags: [approximation, relaxation, randomness]
difficulty: Mastery
---

## Statement

Divide the points of a graph into two groups so that as many edges as possible run between them. That is *max cut*. It appears when one arranges the layers of a chip or looks for the state of lowest energy of a magnet, and it is hard. If each point tosses a coin, half of the edges are cut on average, and for decades nobody could guarantee much more than that. In 1995 Goemans and Williamson found a way to guarantee 87.8% of the best.

A group is a number $x_i = \pm 1$. An edge between $i$ and $j$ is cut if $x_i x_j = -1$. Now allow more than two directions: each point gets an arrow $v_i$ of length 1 in a space with $d$ dimensions, and $x_i x_j$ becomes the dot product $v_i \cdot v_j$. Arrows can be arranged so that neighbors point away from each other as much as possible. Then a random plane through the origin divides the arrows into two groups.

`W` is a symmetric matrix of shape $(n, n)$ with the weights of the edges, all at least 0, and a diagonal of 0. Write

- `spread(W, dim, rounds, rng)`: the arrows, an array of shape $(n, d)$ with rows of length 1. Start with `rng.normal(size=(n, dim))`, each row divided by its length. In every round, go through the points in the order of their numbers and turn each arrow at once to the direction that is best while all others stay where they are:

$$v_i \leftarrow -\frac{p_i}{\lVert p_i \rVert} \qquad p_i = \sum_j W_{ij}\, v_j$$

- `cut_by_planes(W, V, tries, rng)`: each row $r$ of `rng.normal(size=(tries, dim))` stands for a plane, and point $i$ is on its one side if $v_i \cdot r \ge 0$. Returns `(value, side)`: the largest total weight of the cut edges among all tries, and an array of $n$ values `True` or `False` for it, the first one if several are equally good.
- `upper_bound(W, V)`: a number that no cut exceeds. With $\lambda_i = \lVert p_i \rVert$, and $\mu$ as the smallest eigenvalue of $W + \operatorname{diag}(\lambda)$, it is

$$\frac{1}{4}\Big( \sum_{i,j} W_{ij} + \sum_i \lambda_i - n\,\mu \Big)$$

### Example

A ring of five points, then a random graph with 12 points, and one with 100. `edges` is the total weight.

```python
rng = np.random.default_rng(1)
ring = np.roll(np.eye(5), 1, axis=0) + np.roll(np.eye(5), -1, axis=0)
graphs = [ring]
for n, share in ((12, 0.5), (100, 0.1)):
    half = np.triu(rng.random((n, n)) < share, 1).astype(float)
    graphs.append(half + half.T)
for W in graphs:
    V = spread(W, dim=15, rounds=100, rng=rng)
    value, side = cut_by_planes(W, V, tries=200, rng=rng)
    print(f"edges {W.sum() / 2:.0f}, cut {value:.0f}, no cut above "
          f"{upper_bound(W, V):.3f}")
```

```text output
edges 5, cut 4, no cut above 4.523
edges 32, cut 23, no cut above 23.404
edges 492, cut 349, no cut above 370.935
```

A cut of these graphs is a whole number. So for the second one, 23 is proved to be the best.

### Rules

- `W` is symmetric, and each edge stands in it twice. The value of a cut counts it once.
- A point without neighbors, for which $p_i = 0$, keeps its arrow.
- `value` is a Python `float`, `side` has the type `bool`.
- `upper_bound` is a valid bound for *any* arrows, also for bad ones. It is a `float`.
- `W` and `V` are not changed.

### Hints

<details>
<summary>Hint 1: one arrow after the other</summary>

`W[i] @ V` is $p_i$. Within a round, a later point has to see the new arrows of the earlier ones. So this loop cannot be replaced by one product.

</details>

<details>
<summary>Hint 2: the value of a cut</summary>

If `side` says who is on the one side, `W[side][:, ~side]` holds the edges from there to the other side. Is each of them in it once or twice?

</details>

<details>
<summary>Hint 3: the smallest eigenvalue</summary>

`np.linalg.eigvalsh` returns the eigenvalues of a symmetric matrix in rising order.

</details>

## Theory

### Why 87.8%?

Let $\theta$ be the angle between two arrows. A random plane separates them with probability $\theta / \pi$. In the problem with arrows, the edge between them counts $\frac{1}{2}(1 - \cos\theta)$. For every angle,

$$\frac{\theta}{\pi} \;\ge\; 0.878 \cdot \frac{1 - \cos\theta}{2}$$

where the worst case is at about 133.6°. So the expected cut is at least 0.878 times the value of the arrows. And the best arrows have at least the value of the best cut, since a cut is a special case: all arrows on one line.

For the ring of five, the best arrows turn by 144° from each point to the next, and their value is 4.523. A plane cuts 4 edges, always, and more is not possible for a ring of odd length.

### Why the upper bound holds

Take any cut $x$ with $x_i = \pm 1$ and any numbers $\lambda_i$. The sum over $\lambda_i x_i^2$ is $\sum_i \lambda_i$, and $x$ has the squared length $n$. So

$$x^T W x = x^T \big(W + \operatorname{diag}(\lambda)\big)\, x - \sum_i \lambda_i \;\ge\; n\,\mu - \sum_i \lambda_i$$

The value of the cut is $\frac14 \big( \sum_{ij} W_{ij} - x^T W x \big)$, and with this inequality it cannot exceed the formula above. No property of the arrows was needed. They only suggest good $\lambda$. If they are the best ones, $p_i = -\lambda_i v_i$ holds for all $i$ and $\mu$ is 0, and the bound is exactly the value of the arrows.

## Explanation

`spread` is a simple way to solve a *semidefinite program*. The usual way has one unknown matrix of all dot products and is slow for large graphs. With arrows in about $\sqrt{2n}$ dimensions, turning one after the other almost always ends at the best arrangement. And one does not have to trust that: `upper_bound` checks it. If the arrows are bad, the bound is weak, but never wrong.

A frequent mistake is to turn all arrows at the same time. Two neighbors that point in the same direction then both turn around, and are the same again. Another one is to forget the factor for the edges that stand in `W` twice.

In practice, the cuts are much closer to the bound than 87.8%, as in the example with 100 points. Moving single points to the other side as long as it helps makes them better still. But as a guarantee, the number may be the last word: if a well-known conjecture on another problem is true (the unique games conjecture), no fast method can promise more.

## Afterwards

<details>
<summary>How does one get from arrows to two groups of points?</summary>

By a random plane through the origin. Each side is a group. Two arrows with the angle θ are separated with probability θ/π.

</details>

<details>
<summary>Why is the value of the best arrows at least that of the best cut?</summary>

Because a cut is a special case: arrows that point in only two opposite directions. With more freedom, the best value can only grow.

</details>

<details>
<summary>Your cut has the weight 349, and the upper bound is 370.9. What do you know?</summary>

That the best cut lies between the two. So yours has at least 94% of the weight of the best one, whatever that is.

</details>
