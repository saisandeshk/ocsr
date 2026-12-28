---
name: problem-93-hierarchical-single-link-distance
title: "Join the two closest, again and again (hierarchical clustering)"
tags: [clustering, hierarchy]
difficulty: Intermediate
---

## Statement

At the start, every point is a cluster of its own. Then the two closest clusters are joined, and again the two closest, until as many are left as you want. The order of these steps is a family tree of the points, and the distances at which they happened show where the groups are: as long as points of the same group are joined, the distances are small.

What is the distance between two clusters? There are two common answers, and they lead to different shapes:

- `"single"`: the distance of the two closest points, one from each cluster.
- `"complete"`: the distance of the two farthest points.

Write `join_closest(X, clusters, link)`. `X` is `(N, d)`. It returns the pair `(labels, heights)`:

- `labels`, `(N,)`, holds the cluster of each point. The clusters are numbered from 0 in the order in which they first appear in the rows.
- `heights` is the list of the distances at which clusters were joined, one number for each of the $N - $ `clusters` steps.

### Example

A chain with slowly growing gaps, and one point apart. With `"single"`, the chain stays together, because each point is close to the next one. With `"complete"`, it is cut in two, because its ends are far from each other, and the second half even takes in the point apart. The last height with `"single"` for one cluster, 4.0, is much larger than all before it: that is the gap to the point at 10.

```python
X = np.array([[0.0], [1.0], [2.1], [3.3], [4.6], [6.0], [10.0]])
for link in ("single", "complete"):
    print(link, join_closest(X, 2, link)[0])
    print([round(h, 1) for h in join_closest(X, 1, link)[1]])
```

```text output
single [0 0 0 0 0 0 1]
[1.0, 1.1, 1.2, 1.3, 1.4, 4.0]
complete [0 0 0 0 1 1 1]
[1.0, 1.2, 1.4, 3.3, 5.4, 10.0]
```

### Rules

- The distance of two points is the root of the summed squares of the differences.
- If several pairs of clusters are equally close, take the pair whose first cluster has the smallest row number in it, and among those the one whose second cluster has the smallest.
- `clusters` lies between 1 and `N`. Any other `link` than the two is a `ValueError`.
- The heights are plain `float`s.

### Hints

<details>
<summary>Hint 1: a table that shrinks</summary>

Start with the table of the distances of all points. After a step, two of its rows describe clusters that are now one. Do you have to go back to the points to find the new row?

</details>

<details>
<summary>Hint 2: from two rows to one</summary>

The closest point of A or B to a cluster C is the closest of A or the closest of B. What does this say about the two distances that you already have? And for the farthest point?

</details>

<details>
<summary>Hint 3: rows that are gone</summary>

Instead of removing a row and a column, give them a value that never wins. What do you do with the distance of a cluster to itself?

</details>

## Explanation

The points are needed only once, for the first table. After that, the distance of a joined cluster to any other is the smaller (or the larger) of the two old distances. So a step costs a pass over the table, and no list of members is needed.

The rows of clusters that no longer exist hold `inf`, and so does the diagonal. `argmin` returns the first of several equal places in the order of the rows, which is the rule for ties, as long as the joined cluster keeps the smaller of the two numbers.

`"single"` can follow rivers and rings, like [DBSCAN](problem-96-dbscan-region-query). It pays for this with chains: a few stray points between two groups are a bridge, and the groups become one. `"complete"` makes compact groups of similar width and cuts long shapes. Between them lie the mean of all distances, and Ward's rule, which joins the two clusters that lose the least accuracy if both get the same center. The latter is the default of scikit-learn.

The heights help to choose the number of clusters: cut where the next step would be much larger than the last one. With both rules here, the heights never fall.

Finding the smallest number of an $N \times N$ table $N$ times costs $N^3$. For more than a few thousand points, one uses `scipy.cluster.hierarchy.linkage`, which needs $N^2$.

## Afterwards

<details>
<summary>How do single link and complete link differ?</summary>

Single link takes the two closest points of two clusters and can follow long shapes, but a few stray points join two groups. Complete link takes the two farthest and makes compact groups.

</details>

<details>
<summary>How do you see from the steps how many groups there are?</summary>

The distances at which clusters are joined stay small within groups. A sudden large one means that two real groups are being joined.

</details>
