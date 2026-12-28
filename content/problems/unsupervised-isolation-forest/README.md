---
name: unsupervised-isolation-forest
title: Who is alone after a few cuts?
tags: [machine-learning, anomaly-detection, trees]
difficulty: Intermediate
---

## Statement

Among a million payments, a few are strange, and nobody has marked which. An *isolation forest* finds them with an odd idea: cut the data at random, again and again, and count the cuts until a point is alone. A point in the middle of a crowd needs many. One that lies far away is alone after two or three.

A tree is made of random questions. At each node, a feature is drawn, then a threshold between the smallest and the largest value that this feature has there. This goes on until a point is alone or the tree is deep enough.

```text
{"leaf": True, "size": 1}

{"leaf": False, "feature": 0, "threshold": 2.5, "left": ..., "right": ...}
                                              below it   at least 2.5
```

Write three functions. The starter brings `expected_cuts(n)` along: how many cuts it takes on average to isolate a point among $n$, and 0 for $n \le 1$.

- `build_isolation_tree(input, max_depth, rng)` grows one tree on the rows $(N, D)$. A node is a leaf if `max_depth` is 0, if at most one row is left, or if the drawn feature has the same value in all rows.
- `path_length(tree, x)` returns the number of questions on the way of the row $x$ down to its leaf. If several rows were left there, add `expected_cuts(size)` for the cuts that were not made.
- `anomaly_scores(forest, input, sample_size)` returns a score for each row, $2^{-\bar{h} / c}$. $\bar{h}$ is the mean path length over all trees, and $c$ is `expected_cuts(sample_size)`.

### Example

A crowd around 0, and one point at $(6, 6)$. It is alone after one or two cuts. A point of the crowd needs more than ten.

```python
rng = np.random.default_rng(0)
points = np.vstack([rng.normal(size=(100, 2)), [[6.0, 6.0]]])
forest = [build_isolation_tree(points, 8, rng) for _ in range(100)]
for row in (100, 0):
    print(np.mean([path_length(tree, points[row]) for tree in forest]).round(1))
scores = anomaly_scores(forest, points, len(points))
print(scores.argmax(), scores.max().round(2), np.median(scores).round(2))
```

```text output
1.6
11.6
100 0.88 0.43
```

### Rules

- In each node: first `rng.integers(D)` for the feature, then `rng.uniform(low, high)` for the threshold. Then the left tree is built, and after it the right one.
- Rows below the threshold go left, all others right.
- `input` is not changed.

### Hints

<details>
<summary>Hint 1: a tree that asks at random</summary>

It has the form of every tree here: is this a leaf? If not, draw a question, divide the rows, and call yourself for both sides with one level less.

</details>

<details>
<summary>Hint 2: counting on the way down</summary>

A loop with a counter that goes on until it stands in a leaf is enough.

</details>

<details>
<summary>Hint 3: from the length to the score</summary>

`2.0 ** (-mean / c)`. What does it give for a mean of 0, and what if the mean is exactly $c$?

</details>

## Theory

### Why cuts at random find the strange ones

The threshold is drawn evenly between the smallest and the largest value. If one point lies far away, most of this range is the empty space between it and the others, and most cuts fall there. One such cut, and the point is alone. In the middle of a crowd, a cut divides the crowd in two, and it takes about $\log_2 N$ of them to be alone.

Nothing had to be said about what is normal: no distances, no shape of the crowd. This is why it is fast, and why columns of different size need no scaling.

### Reading the score

A row that needs as many cuts as the average has $2^{-1} = 0.5$. If it needs none, 1. Near 0.5 everywhere means that nothing stands out. Above about 0.6 it is worth looking. The score sorts the rows, and where to draw the line is for the person to decide who has to look at them.

## Explanation

A tree need not be grown to the end. With `max_depth` one saves the work for the crowd, whose exact lengths nobody needs. `expected_cuts(size)` makes up for it: $2 \left(\ln(n - 1) + 0.577\right) - \frac{2(n - 1)}{n}$ is the average depth in a random tree with $n$ leaves.

In the original method, each tree sees only 256 rows, drawn at random. This is not only for speed. In a small sample, a group of strange points becomes a few single ones, and they no longer hide each other.

The method looks at one feature at a time. A person of 1.60 meters is normal and one of 120 kilograms too, and both together may be strange. Such a combination is found less well, since no single cut separates it.

`sklearn.ensemble.IsolationForest` returns the scores with the opposite sign: there, *low* means strange.

## Afterwards

<details>
<summary>Why is an outlier isolated by fewer random cuts than a point in the crowd?</summary>

Between it and the others is much empty space, and most random thresholds fall into it. One of them is enough to separate it.

</details>

<details>
<summary>What does a score of 0.5 in an isolation forest mean?</summary>

The row needs as many cuts as an average one. It does not stand out.

</details>
