---
name: unsupervised-kmeans-plus-plus-init
title: A good start (k-means++)
tags: [machine-learning, clustering, sampling]
difficulty: Intermediate
---

## Statement

Where k-means [comes to rest](unsupervised-kmeans-centroid-update) depends on where it starts. If two of the first centers lie in the same heap of points, they often stay there and share it, while two other heaps have to make do with one center. *K-means++* spreads the first centers out:

1. The first center is a point drawn at random.
2. For each point, look how far it is from the nearest center chosen so far, and square this distance.
3. Draw the next center among the points, with these squares as weights. A point that is twice as far away is drawn four times as often, and one that is a center already has the weight 0.
4. Repeat 2 and 3 until there are $k$ centers.

Write `kmeans_plus_plus_init(X, k, seed=0)`. `X` is $(N, D)$. Return the $k$ chosen rows, $(k, D)$, in the order in which they were chosen.

### Example

Three heaps, near 0, near 100 and near 200. For each seed, the three centers come from three different heaps.

```python
X = np.array([[0.0], [1.0], [2.0], [100.0], [101.0], [200.0], [202.0]])
for seed in range(4):
    print(kmeans_plus_plus_init(X, 3, seed)[:, 0])
```

```text output
[200.   0. 100.]
[100. 202.   0.]
[200.   1. 101.]
[200.   0. 101.]
```

### Rules

- Use one generator, `rng = np.random.default_rng(seed)`. Draw the first index with `rng.integers(N)` and every further one with `rng.choice(N, p=weights)`, where the weights add up to 1.
- If all weights are 0, because every point lies on a center, draw the next index with `rng.integers(N)`.
- `k` lies between 1 and $N$, otherwise raise a `ValueError`.
- `X` is not changed, and the result is a copy.

### Hints

<details>
<summary>Hint 1: the distance to the nearest center</summary>

You need not compare each point with all centers again. Keep the smallest square so far for each point. When a new center comes, only the distance to this one is new.

</details>

<details>
<summary>Hint 2: from squares to weights</summary>

`rng.choice` wants probabilities. Divide by the sum, and look first whether the sum is 0.

</details>

## Theory

### Why not always the farthest point

One could take the point that is farthest from all centers, without any chance. In clean data this works well. But the farthest point is often an outlier, a mistake in the data, and it would become a center every time. With weights, a single far point has a good chance, but a heap of many points at a middle distance has a better one, because their weights add up.

### Why the square

K-means makes the sum of the *squared* distances small. With the squares as weights, a point is drawn as often as its share in the present sum: each step looks where the most is to be gained. For this rule, Arthur and Vassilvitskii proved in 2007 that the start alone is already good. On average, its sum is at most $8 (\ln k + 2)$ times the best one that is possible. For a start at random there is no such limit.

## Explanation

`np.minimum(nearest, squares)` keeps the smaller one for each point, so every new center costs one pass over the points. All together it takes about as long as a single step of k-means, and usually saves many.

A chosen point has the weight 0 and cannot be drawn again, so $k$ different points are chosen as long as there are that many. The special case comes up with data in which many rows are the same.

In scikit-learn this is `init="k-means++"`, which is what `KMeans` does if nothing is said. It draws several candidates in each step and keeps the one that lowers the sum most.

## Afterwards

<details>
<summary>How does k-means++ choose its next center?</summary>

It draws a point at random, with the squared distance to the nearest center chosen so far as its weight.

</details>

<details>
<summary>Why is the next center drawn, and not the farthest point taken?</summary>

The farthest point is often an outlier. By drawing, a heap of many points at a middle distance has a better chance than one single point far away.

</details>
