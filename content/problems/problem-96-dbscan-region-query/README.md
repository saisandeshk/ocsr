---
name: problem-96-dbscan-region-query
title: Clusters that grow from point to point (DBSCAN)
tags: [clustering, density, graph-traversal]
difficulty: Intermediate
---

## Statement

[K-means](unsupervised-kmeans-assignment) finds round heaps. A ring, a river on a map, or a crescent is no heap, and it cuts them into pieces. DBSCAN lets a cluster grow: it starts at a [core point](problem-95-dbscan-core-point), takes in everything within the distance `eps`, goes on from each core point that it has reached, and stops when nothing new is found.

Write `dbscan(X, eps, min_points)`. `X` is `(N, d)`, and the result is `(N,)`, a cluster number for each point.

- Two core points within the distance `eps` of each other are in the same cluster.
- A border point belongs to the cluster of a core point near it. It takes in nobody.
- Noise gets the number -1.
- Clusters are numbered 0, 1, 2, … by their first core point in the order of the rows.

A point is a core point if at least `min_points` points lie within `eps`, itself included. A point at exactly the distance `eps` is within.

### Example

A ring of 12 points, three points in its middle, and one far away. No center has to be chosen, and no number of clusters.

```python
t = np.arange(12) * np.pi / 6
ring = 5 * np.column_stack([np.cos(t), np.sin(t)])
middle = np.array([[0.0, 0], [1, 0], [0, 1]])
X = np.vstack([ring, middle, [[20.0, 0]]])
print(dbscan(X, eps=2.7, min_points=3))
```

```text output
[ 0  0  0  0  0  0  0  0  0  0  0  0  1  1  1 -1]
```

### Rules

- A border point near core points of several clusters gets the lowest of their numbers.
- Long chains of thousands of points are fine: no recursion.

### Hints

<details>
<summary>Hint 1: a search in a graph</summary>

Draw an edge between two core points that see each other. What are the clusters in this drawing? Which search do you know that visits everything that can be reached from one node?

</details>

<details>
<summary>Hint 2: a list of points to look at</summary>

Keep a list of the points that were taken in, but whose surroundings were not looked at yet. When does a point get onto it, and how do you make sure that it gets there only once?

</details>

<details>
<summary>Hint 3: who may take in others</summary>

A point that comes from the list is a core point or a border point. For which of the two do you look at the surroundings?

</details>

## Explanation

This is the search for connected parts of a graph, with one difference: border points are reached and do not lead on. If they did, two clusters that share a single thin point between them would melt into one.

The label does the bookkeeping. A point gets its number at the moment when it is put on the list, and only points without a number are put there. So each point is looked at once.

Because a cluster is finished before the next one starts, a border point between two clusters goes to the one with the lower number. With another order of the rows it could be the other one. The core points and the noise do not depend on the order.

The table of all distances needs $N^2$ numbers, 80 GB for 100,000 points. Real programs ask a tree of the points for the neighbors within `eps`, one point at a time. That question is called a region query.

`DBSCAN(eps, min_samples)` of scikit-learn returns the same numbers, with -1 for noise. HDBSCAN removes the hardest choice: it goes through all values of `eps` and keeps the clusters that last longest.

## Afterwards

<details>
<summary>How does DBSCAN build a cluster?</summary>

It starts at a core point, takes in everything within a fixed distance, and goes on from each core point that it reached.

</details>

<details>
<summary>Why must a border point not take in others?</summary>

Two separate clusters that share one thin point between them would become one.

</details>

<details>
<summary>What do you have to choose for DBSCAN, and what not?</summary>

The distance and the number of points that make a crowd. Not the number of clusters.

</details>
