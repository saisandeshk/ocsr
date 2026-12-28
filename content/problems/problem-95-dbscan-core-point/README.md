---
name: problem-95-dbscan-core-point
title: "Is it crowded here? (core points)"
tags: [clustering, density]
difficulty: Beginner
---

## Statement

[K-means](unsupervised-kmeans-assignment) puts every point into some cluster, also the one that lies far away from everything. Another idea is to look at how crowded it is around a point. That tells three kinds of points apart:

- A `"core"` point has at least `min_points` points within the distance `eps`, itself included.
- A `"border"` point has fewer, but there is a core point within `eps` of it.
- All others are `"noise"`.

```text
        o   o
      o   o   o      x                        z
        o   o

      o  core        x  border                z  noise
```

Write `kinds_of_points(X, eps, min_points)`. `X` is `(N, d)`. The result is a list of `N` words.

### Example

Points on a line. The points 0, 1 and 2 are close to each other, and 1 has both of the others within its reach. 7 and 8 see each other, but two points are not a crowd.

```python
X = np.array([[0.0], [1.0], [2.0], [7.0], [8.0], [20.0]])
print(kinds_of_points(X, eps=1.0, min_points=3))
print(kinds_of_points(X, eps=1.0, min_points=2))
```

```text output
['border', 'core', 'border', 'noise', 'noise', 'noise']
['core', 'core', 'core', 'core', 'core', 'noise']
```

### Rules

- The distance is the root of the summed squares of the differences. A point at exactly the distance `eps` is within reach.
- Being close to a border point makes nobody a border point.

### Hints

<details>
<summary>Hint 1: a table of yes and no</summary>

Which points are within reach of which? Write it as an `(N, N)` array of truth values. What is the sum of a row?

</details>

<details>
<summary>Hint 2: the same table again</summary>

For a border point, only the core points in its row matter. How do you leave out the other columns?

</details>

## Explanation

One table answers both questions. Its row sums say who is a core point. The columns of the core points, looked at row by row, say who is close to one.

The two numbers belong together. `min_points` says how many points make a crowd, and `eps` how close they have to be. A usual way to choose: fix `min_points` at about twice the number of columns, compute for each point the distance to its neighbor of that rank, and sort these distances. Up to some point they grow slowly, and then they shoot up. The value at the bend is a good `eps`.

One `eps` for all places is also the weakness of the method. If one group is ten times denser than another, no single value fits both: either the thin one becomes noise, or the dense one melts together with its surroundings.

The definition says nothing about clusters yet. They come from [linking the core points](problem-96-dbscan-region-query) that see each other.

`DBSCAN` in scikit-learn counts the point itself too, as here. Its `core_sample_indices_` are the row numbers of the core points.

## Afterwards

<details>
<summary>What is a core point, a border point, and noise?</summary>

A core point has enough neighbors within a fixed distance. A border point does not, but it lies near a core point. Noise is everything else.

</details>

<details>
<summary>What does a density method do that k-means cannot?</summary>

It can say that a point belongs nowhere.

</details>
