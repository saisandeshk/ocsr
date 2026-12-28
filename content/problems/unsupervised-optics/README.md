---
name: unsupervised-optics
title: A walk that shows all densities at once (OPTICS)
tags: [clustering, density]
difficulty: Advanced
---

## Statement

[DBSCAN](problem-96-dbscan-region-query) needs a radius, and there may be none that is right. A city has crowded quarters and loose suburbs. With a small radius the suburbs fall apart, and with a large one two quarters run together. *OPTICS* does not choose. It walks through all points, always to the one that is reached most cheaply from what it has seen, and writes down what each step cost. In this list, groups are valleys, narrow and wide ones, deep and flat ones.

Two distances are needed. The *core distance* of a point $p$ is the distance at which it has `min_points` points around it, itself included. The *reachability* of $q$ from $p$ is

$$\max\big(\text{core}(p),\; \lVert p - q \rVert\big)$$

The walk goes like this. All points begin with the reachability $\infty$. Take the first point. Then repeat until all points have been visited: for each point not visited yet, lower its reachability to that from the point visited last, if this is smaller. Go to the unvisited point with the smallest reachability.

- `optics(X, min_points)` returns `(order, reach)`. `order` holds the point numbers in the order of the walk, $(N,)$, and `reach` the final reachability of each point, $(N,)$: `reach[i]` belongs to point $i$. `X` is $(N, D)$.
- `valleys(order, reach, eps)` cuts the list at the height `eps` and returns a group number for each point, $(N,)$. Go through the points in the order of the walk. One with a reachability above `eps` begins a new group. All others belong to the group of the point before. Groups are numbered from 0 in the order of the walk.

### Example

Two dense groups, 2 apart, and a loose one far away. The bars show the reachability in the order of the walk. To separate the first two, one must cut below 1.5. Then the loose group falls apart.

```python
rng = np.random.default_rng(1)
dense = [0.2 * rng.normal(size=(15, 2)) + [2 * i, 0] for i in (0, 1)]
X = np.vstack([*dense, 2 * rng.normal(size=(15, 2)) + [20, 0]])
order, reach = optics(X, min_points=4)
heights = np.minimum(np.ceil(reach[order] / 0.4), 8).astype(int)
for level in range(8, 0, -1):
    print("".join("#" if h >= level else " " for h in heights).rstrip())
for eps in (1.0, 3.0):
    print(eps, np.bincount(valleys(order, reach, eps)))
```

```text output
#                             ##
#                             ##
#                             ##          ###
#                             ###         ###
#              #              ####    #######
#              #              ###############
#             ##              ###############
#############################################
1.0 [15 15  1  1  1  1  1  3  1  1  1  1  1  1  1]
3.0 [30 15]
```

### Rules

- The walk begins at point 0. If several unvisited points have the same reachability, the one with the smallest number is next.
- The first point keeps the reachability $\infty$.
- $1 \le$ `min_points` $\le N$, otherwise raise a `ValueError`.
- `X` is not changed.

### Hints

<details>
<summary>Hint 1: the core distances</summary>

Sort each row of the table of distances. The first entry is 0, the point itself. In which place stands the core distance?

</details>

<details>
<summary>Hint 2: only the unvisited</summary>

A point that was visited must neither be chosen again nor have its reachability changed. `np.where(visited, np.inf, reach)` hides it from `argmin`. What does `argmin` return at the very beginning, when all are infinite?

</details>

## Theory

### Why valleys are groups

Inside a dense group, the next point is always close, and the steps are cheap. The walk therefore finishes the whole group before it pays the price for leaving it. This price appears once, as a high bar: the first point of the next group. Then the steps are cheap again. So each group is a run of low bars after a high one.

The walk is that of [Dijkstra's method](sheet-dijkstra-shortest-paths) with another cost: not the length of the whole way, but the largest single step. The bars are the lengths of the edges of a tree that connects all points as cheaply as possible.

### Why the core distance is in it

Without it, a chain of single points between two groups would be a bridge with cheap steps. A point in a thin region has a large core distance, so every step from it is expensive, however close the next point is.

## Explanation

Cutting at the height `eps` gives the groups that DBSCAN would find with this radius, apart from points at the border. One walk therefore contains the results for *all* radii. In the example, no single cut finds the three groups. A person sees them at once in the picture, and programs find them by looking for steep walls instead of one height. That is what `OPTICS` in scikit-learn does, with a method called `xi`.

A related method, HDBSCAN, builds a tree of all cuts and keeps the groups that survive the longest. It is the better choice today, if one wants labels and not a picture.

A lonely point can be recognized by its high bar, followed by another high one. In `valleys` it gets a group of its own, which one can call noise.

The function here computes all $N^2$ distances. The original looks only at neighbors within a largest radius, with the help of a tree for the search.

## Afterwards

<details>
<summary>For which data does DBSCAN find no suitable radius?</summary>

For groups of different density. The radius that separates two dense groups breaks a loose one into pieces.

</details>

<details>
<summary>What does OPTICS return instead of groups?</summary>

An order of the points, and for each the cost of reaching it. Groups are valleys in this sequence.

</details>

<details>
<summary>Why does a thin chain of points between two groups not connect them?</summary>

In a thin region the core distance is large, so every step from there is expensive.

</details>
