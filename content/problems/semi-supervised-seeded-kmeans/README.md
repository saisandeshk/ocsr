---
name: semi-supervised-seeded-kmeans
title: A few names for the heaps (seeded k-means)
tags: [semi-supervised, clustering]
difficulty: Intermediate
---

## Statement

[K-means](unsupervised-kmeans-assignment) begins with centers drawn at random, and may end with one center for two heaps. And its groups have numbers and no names. Both troubles disappear if somebody marks a handful of points: these are of kind 0, those of kind 1. The marked points are called *seeds*. Each first center is the mean of the seeds of one kind.

There are two ways to go on. The seeds can stay where they were put, whatever the centers do. Or they are only used for the start, and later they are points like all others. If you trust the marks, take the first way. If one of them may be wrong, the second one can correct it.

Write `seeded_kmeans(X, seeds, rounds=100, keep=True)`. `X` is $(N, D)$. `seeds` is $(N,)$ with a group from $0$ to $K - 1$, or $-1$ for the points that nobody has marked. Begin with the means of the seeds, and repeat:

1. Each point goes to its nearest center. If `keep` is true, the seeds go to their own group instead.
2. Each center moves to the mean of its points. A center without points stays where it is.

Stop after `rounds` rounds, or earlier if no point has changed its group since the last round. Return the pair `(labels, centers)` with the shapes $(N,)$ and $(K, D)$.

### Example

Four heaps in a row, two pairs of them close together. A start with random centers often goes wrong, and one seed in each heap is enough. Then a wrong seed: the point 10 is marked as one of group 0.

```python
rng = np.random.default_rng(0)
truth = np.arange(200) % 4
X = np.array([0, 4, 20, 24])[truth][:, None] + rng.normal(size=(200, 1))
labels, centers = seeded_kmeans(X, np.where(np.arange(200) < 4, truth, -1))
print((labels == truth).mean(), centers.ravel().round(1))

x = np.array([[0.0], [1.0], [2.0], [9.0], [10.0], [11.0]])
seeds = np.array([0, -1, -1, 1, 0, -1])
for keep in (True, False):
    labels, centers = seeded_kmeans(x, seeds, keep=keep)
    print(keep, labels, centers.ravel().round(1))
```

```text output
0.99 [ 0.   4.1 19.9 24.2]
True [0 0 0 1 0 1] [ 3.2 10. ]
False [0 0 0 1 1 1] [ 1. 10.]
```

### Rules

- $K$ is the largest seed plus 1. If a group from $0$ to $K - 1$ has no seed, or if there is no seed at all, raise a `ValueError`.
- A point at the same distance from several centers goes to the one with the smallest number.
- The labels that are returned are those that step 1 gives for the centers that are returned. With `rounds=0`, these are the centers of the start.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one step, used three times</summary>

"Go to the nearest center, except for the seeds" is needed at the start and after every move. Write it once.

</details>

<details>
<summary>Hint 2: when to stop</summary>

Compute the new labels at the end of a round, from the moved centers. If they are the same as before, another round would change nothing.

</details>

## Theory

### What the seeds do for the search

K-means goes downhill to the nearest valley, and which one that is depends on the start. With 4 heaps of equal size and 4 random points as centers, all four heaps get one in only 9 % of the cases, $4!/4^4$. The mean of a few correct seeds lies *inside* the right heap, and from there, the nearest valley is nearly always the right one.

### What holding them fixed does

With fixed seeds, the method looks for the best grouping *among those that agree with the marks*. The sum of the squared distances still falls in each round, since both steps make it smaller within this set. The price is that a wrong mark is never corrected, and pulls its center for good.

## Explanation

In the last example, the seed at 10 is marked as 0. If it is kept, it pulls the center of group 0 from 1 to 3.2. If it is not kept, the first round already sends it to the other group. The better the marks, the more one gains from keeping them.

The marks can be weaker than names. "These two belong together" and "these two do not" can be said by somebody who knows nothing about the groups themselves. There are versions of k-means that respect such pairs in each assignment.

If the seeds of one group come from two heaps, their mean lies between them, and the method starts in a place where nobody is. That is a hint that your idea of the groups and the heaps in the data are not the same.

`KMeans` in scikit-learn takes the means of the seeds as `init=centers` with `n_init=1`, which is the version with `keep=False`. The labels then have the numbers that you gave.

## Afterwards

<details>
<summary>What two troubles of k-means do a few seeds remove?</summary>

The bad start, and the missing names: group 0 is the kind that you have marked as 0.

</details>

<details>
<summary>When should seeds be kept in their group, and when not?</summary>

Keep them if the marks are certain. If some may be wrong, use them only for the start, so that the points can correct them.

</details>
