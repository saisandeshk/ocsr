---
name: research-smote-oversample
title: New points between old ones, and the test that they spoil (SMOTE)
tags: [research, imbalance, leakage]
difficulty: Intermediate
---

## Statement

Of 1,000 machines, 50 have failed. A model that always says "will not fail" is right in 95 percent of the cases, and a learner likes that. One remedy is to show it the rare ones more often. Copies of the same 50 rows are of little use, since the model learns these 50 by heart. SMOTE (Chawla and others, 2002) makes new ones: take a rare point and one of its nearest rare neighbors, and put a new point somewhere on the line between them.

![Rare points, and new ones on the lines between neighbors](plot.svg)

Write two functions. `X` holds the points of the rare class alone, $(M, D)$.

- `neighbors(X, k)` returns for each point the row numbers of the `k` closest *other* points, $(M, k)$, the closest first. Of equally close ones, the smaller number comes first.
- `smote(X, n, k, rng)` returns `n` new points, $(n, D)$. Draw three times, for all new points at once: `i = rng.integers(M, size=n)` is the point, `j = rng.integers(k, size=n)` says which of its neighbors it is, and `u = rng.random(n)` how far to go: 0 is the point itself, 1 would be the neighbor.

### Example

The labels here are pure chance, so nobody can find the rare ones. `found(X, y, new_X, new_y)` is given. It classifies `new_X` by the nearest neighbor in `X`, and returns the share of the rare ones that it has found.

```python
rng = np.random.default_rng(0)
X, y = rng.normal(size=(1000, 5)), (np.arange(1000) < 50).astype(int)

more = np.vstack([X, smote(X[y == 1], 900, 5, rng)])
labels = np.append(y, np.ones(900, int))
test = rng.random(1900) < 0.3
print("new points first, then the split:",
      round(found(more[~test], labels[~test], more[test], labels[test]), 2))

test = rng.random(1000) < 0.3
train_X, train_y = X[~test], y[~test]
extra = smote(train_X[train_y == 1], 600, 5, rng)
more, labels = np.vstack([train_X, extra]), np.append(train_y, np.ones(600, int))
print("split first, then new points:   ",
      round(found(more, labels, X[test], y[test]), 2))
```

```text output
new points first, then the split: 0.98
split first, then new points:    0.08
```

### Rules

- `k` is smaller than $M$. Two rows of `X` can be equal, and then each is a neighbor of the other at the distance 0.
- Distances are Euclidean.

### Hints

<details>
<summary>Hint 1: not one's own neighbor</summary>

Set the distance of each point from itself to infinity before you sort. Taking the second place of the sorted list goes wrong if two points are equal.

</details>

<details>
<summary>Hint 2: a point on a line</summary>

Between $a$ and $b$ lies $a + u\,(b - a)$. `u` has one number for each new point, and has to be multiplied with a whole row.

</details>

## Theory

### The test that is spoiled

A new point is a mixture of two old ones. If one makes the new points first and divides the data afterwards, then the test contains points whose parents are in the training data. The nearest neighbor of such a test point is one of its parents, or a brother or sister, and has the right label. In the example the labels mean nothing, and still 98 percent are "found". Everything that a model learned in this way is a number that comes from the preparation.

So the split comes first, and new points are made from the training part alone, in each fold again. The same holds for everything that is learned from data: means, encodings, choices of columns.

### What the new points assume

They assume that between two rare points there are rare ones, too. If the rare class consists of several islands, some lines lead through the sea. With categories, the middle between "red" and "green" is nothing at all. In many dimensions, all points are far apart, and the lines go through empty space.

## Explanation

Twenty years later, the result of many comparisons is sober. For strong models such as boosted trees, SMOTE rarely helps more than weights for the classes, or than moving the threshold. It helps weak ones. And whichever of these one uses, the probabilities of the model are wrong afterwards, since it has seen a world in which the rare class is frequent. They [have to be set right again](data-science-class-imbalance).

For a decision, the threshold is the honest place: a probability of 10 percent can be enough to look at a machine, if a failure is expensive.

The library `imbalanced-learn` has SMOTE and a pipeline that applies it only to the training folds. An ordinary pipeline of scikit-learn cannot do this, since its steps may not change the number of rows.

## Afterwards

<details>
<summary>How does SMOTE make new examples of a rare class?</summary>

It takes a rare point and one of its nearest rare neighbors, and puts a new point at a random place on the line between them.

</details>

<details>
<summary>Why must new examples be made after the split into training and test, and not before?</summary>

A new point resembles its parents. If they lie on the other side of the split, the test contains near copies of training points, and the result is far too good.

</details>
