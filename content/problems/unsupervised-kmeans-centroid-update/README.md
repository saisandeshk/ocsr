---
name: unsupervised-kmeans-centroid-update
title: Into the middle (k-means, second half)
tags: [machine-learning, clustering]
difficulty: Beginner
---

## Statement

Every point has [gone to its nearest center](unsupervised-kmeans-assignment). Now the centers move: each into the middle of its own points. Then some points are nearer to another center than before, so they change sides, the centers move again, and so on, until nothing changes any more.

Write `kmeans_update_centroids(input, assignments, centroids)`. `input` is $(N, D)$. `assignments` is $(N,)$ and holds the index of the center of each point. `centroids` is $(K, D)$, the centers as they are now. Return the new centers, $(K, D)$: each is the mean of its points, feature by feature.

A center can lose all its points. The mean of nothing is not a number, so such a center stays where it is.

### Example

The second center has the points 6 and 10 and moves between them. The third one has none.

```python
points = np.array([[0.0], [2.0], [6.0], [10.0]])
centers = np.array([[1.0], [7.0], [99.0]])
print(kmeans_update_centroids(points, np.array([0, 0, 1, 1]), centers))
```

```text output
[[ 1.]
 [ 8.]
 [99.]]
```

### Rules

- Return a new array. The old centers stay as they are, because one compares both to see whether anything has moved.
- The centers may be whole numbers. The means need not be.

### Hints

<details>
<summary>Hint 1: the points of one center</summary>

`input[assignments == k]` picks the rows of the center $k$. A loop over the $K$ centers is fine here, since there are few of them.

</details>

<details>
<summary>Hint 2: where to begin</summary>

If you begin with a copy of the old centers and write in only what you know better, the empty ones take care of themselves. Which type must this copy have?

</details>

## Theory

### Why it comes to an end

K-means makes one number small: the sum of the squared distances of all points to their centers. In the first step, each point changes to a nearer center or stays, so the sum cannot grow. In the second, the centers move, and the mean is the place with the smallest sum of squared distances, so it cannot grow there either. There are only finitely many ways to divide the points into groups. A sum that never grows and cannot fall forever comes to rest.

### Where it comes to rest

At a place from which neither step can improve anything. This need not be the best one. Two centers may share one large group, while a third has two small groups to itself, and no single point would like to change. Another start may end better. So one runs k-means several times and keeps the result with the smallest sum, or [chooses the start with care](unsupervised-kmeans-plus-plus-init).

## Explanation

The mean is taken over the points, `axis=0`, so that each feature keeps its own. Without the axis, every center would get one number for all its features.

With centers of whole numbers, a copy also holds whole numbers, and writing 8.5 into it leaves 8. There is no error, and k-means comes to rest at the wrong place. `centroids.astype(float)` makes the copy and the type in one go.

Without a loop, `np.add.at(sums, assignments, input)` adds up each group at once, and `np.bincount` counts. This pays with thousands of centers.

What one does with an empty center is a matter of choice. Leaving it is the simplest. Scikit-learn moves it to the point that is farthest from its own center, where it can be of use.

## Afterwards

<details>
<summary>What are the two steps that k-means repeats?</summary>

Every point goes to its nearest center, and every center moves to the mean of its points.

</details>

<details>
<summary>Why does k-means always come to an end, and why not always at the best answer?</summary>

Neither step can make the sum of the squared distances grow, so it settles. But it settles where no single step helps any more, and another start might have ended lower.

</details>
