---
name: unsupervised-silhouette-score
title: Are these groups real? (silhouette)
tags: [machine-learning, clustering, evaluation]
difficulty: Intermediate
---

## Statement

K-means finds five groups if you ask for five, and seven if you ask for seven, even in data without any. Nobody has written down the right answer, so you have to judge by the points alone. The *silhouette* asks each point: are you nearer to your own group than to the next one?

For a point, let

- $a$ be its mean distance to all *other* points of its own group,
- $b$ be its mean distance to the points of another group, taken for the group for which this is smallest.

$$s = \frac{b - a}{\max(a, b)}$$

This is near 1 if the point is well inside its group, 0 if it lies between two groups, and negative if it would fit better into the other one.

Write `silhouette_score(X, labels)`. `X` is $(N, D)$, `labels` $(N,)$ holds the group of each point. Return the mean of $s$ over all points as a `float`. Distances are straight lines.

### Example

Two pairs of points, far apart. The right grouping, and one that mixes them.

```python
X = np.array([[0.0], [1.0], [10.0], [11.0]])
print(round(silhouette_score(X, np.array([0, 0, 1, 1])), 3))
print(round(silhouette_score(X, np.array([0, 1, 0, 1])), 3))
```

```text output
0.9
-0.45
```

### Rules

- A point that is alone in its group has $s = 0$. If $a$ and $b$ are both 0, $s$ is 0 as well.
- With fewer than two groups there is nothing to compare: return 0.
- The names of the groups do not matter. They can be any whole numbers.

### Hints

<details>
<summary>Hint 1: all distances once</summary>

Compute the table of all distances between two points, $(N, N)$, at the beginning. Everything else is a mean over some of its columns.

</details>

<details>
<summary>Hint 2: the point itself</summary>

In the row of a point stands its distance to itself, 0. It must not count in the mean for $a$. By how much do you have to divide the sum?

</details>

<details>
<summary>Hint 3: a table of means</summary>

For each point and each group, compute the mean distance: a table $(N, \text{groups})$. For $b$, set the entry of the own group to infinity and take the smallest of each row.

</details>

## Theory

### Choosing the number of groups

Run k-means with 2, 3, 4 and more groups, and compare the silhouettes. The sum of the squared distances, which k-means makes small, is no help here: it falls with every further group, and is 0 when each point has a group of its own. The silhouette does not. If a natural group is cut in two, $b$ becomes small for its points, since the next group lies right beside them.

### What it prefers

$a$ and $b$ are mean distances, so the measure likes round groups of about the same size, as k-means does. For two rings, one inside the other, it gives a poor grade to the right answer. A high silhouette says that there are compact heaps. A low one does not say that there is no structure.

## Explanation

The division by the number of others, not of all members, is the place where most mistakes happen. With the mean over the whole group, the 0 for the point itself makes $a$ too small, and every grouping looks better than it is. In small groups this is a lot: in a pair, $a$ would be half as large.

The table of all distances takes $N^2$ numbers. For 10,000 points that is 800 megabytes. `sklearn.metrics.silhouette_score` computes it in pieces, and with `sample_size` it uses only some of the points.

## Afterwards

<details>
<summary>What does a silhouette near 0 say about a point?</summary>

It lies on the border: it is as far from its own group as from the next one.

</details>

<details>
<summary>Why can the sum of squared distances not tell how many groups there are?</summary>

It falls with every further group, down to 0 when each point is a group. The silhouette gets worse when a natural group is cut in two.

</details>

<details>
<summary>What do you have to look out for when you compute a point's mean distance to its own group?</summary>

The point itself must not be counted. The sum is divided by the number of the others.

</details>
