---
name: problem-57-knn-classification
title: Ask the nearest neighbors
tags: [classification, nearest-neighbors]
difficulty: Beginner
---

## Statement

The simplest classifier learns nothing. It keeps all examples, and when a new point comes, it looks for the $k$ examples that lie closest and lets them vote. It is a good first try for any problem, and the search inside is the same one that a vector database does.

Write `knn_classify(X, labels, queries, k)`.

- `X`, `(N, d)`, holds the examples, and `labels`, `(N,)`, their classes as whole numbers from 0.
- `queries`, `(Q, d)`, holds the new points.
- The result is the class with the most votes for each query, `(Q,)`.

The distance is the usual one, the root of the summed squares of the differences.

Votes can be tied. With $k = 4$, two neighbors may say 0 and two say 1. Then the class of the closest neighbor among the tied classes wins.

### Example

The example at 2.0 carries a wrong label. A single neighbor believes it. Three neighbors outvote it.

```python
X = np.array([[1.0], [1.4], [2.0], [2.5], [8.0], [9.0]])
labels = np.array([0, 0, 1, 0, 1, 1])
queries = np.array([[2.1], [8.4]])
for k in (1, 3):
    print(k, knn_classify(X, labels, queries, k))
```

```text output
1 [1 1]
3 [0 1]
```

### Rules

- If two examples are equally far away, the one with the smaller row number counts as closer.
- `k` is between 1 and `N`. No loop over the queries.

### Hints

<details>
<summary>Hint 1: every query against every example</summary>

You need a table of distances, `(Q, N)`. Which axes do you have to add, so that `queries - X` pairs all of them? Does the root change which examples are closest?

</details>

<details>
<summary>Hint 2: sorting with a memory</summary>

`np.argsort` has the option `kind="stable"`. What does it promise about equal values?

</details>

<details>
<summary>Hint 3: let the neighbors carry the result</summary>

Give each neighbor the number of votes that its class got. The neighbors are sorted by distance. Which one do you want, and what does `argmax` return if several are equal?

</details>

## Explanation

After the table of distances, everything happens in the sorted neighbors `(Q, k)`. For each of them, the solution counts how many of the $k$ have the same class. The first neighbor with the largest count has the right class, and because the neighbors are sorted by distance, the rule for ties is kept without another line.

A larger $k$ makes the answer calmer: single wrong labels no longer matter. If it is too large, small classes disappear, because far points of the large class join the vote. With $k = N$, every query gets the most frequent class.

The method depends completely on what "close" means. If one column holds salaries and another one ages, a difference of 1,000 dollars drowns 40 years of age. So the columns are [brought to the same scale](math-feature-scaling) first. With hundreds of columns, all points are nearly equally far away, and the neighbors lose their meaning.

`KNeighborsClassifier` of scikit-learn gives a tied vote to the smallest class number. For millions of examples, one does not compute all distances: trees or graphs lead to points that are close without looking at every example.

## Afterwards

<details>
<summary>What does a nearest-neighbor classifier learn in training?</summary>

Nothing. It stores the examples, and all the work happens when a question comes.

</details>

<details>
<summary>What does a larger k change?</summary>

Single wrong labels lose their power, and the borders get smoother. If it is too large, small classes are outvoted by far points.

</details>

<details>
<summary>What has to be done with the columns before distances are computed?</summary>

They have to be on the same scale. Otherwise the column with the largest numbers decides alone.

</details>
