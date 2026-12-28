---
name: decision-trees-best-split-minimal-tree
title: Grow a tree
tags: [machine-learning, decision-trees, recursion]
difficulty: Intermediate
---

## Statement

A decision tree is grown from the top. Among all questions of the form "is feature $j$ at most $t$?" it takes the one with the largest [gain](decision-trees-information-gain). The answers divide the rows into two groups, and with each group it does the same again, until a group is pure or the tree is deep enough.

Write three functions. `input` has the shape $(N, D)$, one row for each of $N$ examples and one column for each of $D$ features. `labels` is $(N,)$, whole numbers.

`find_best_split(input, labels)` returns `(feature, threshold, gain)` for the best question, or `None` if no question gains anything.

`build_tree(input, labels, max_depth)` returns the tree. A node is a dict, and there are two kinds:

```text
{"leaf": True, "prediction": 1}

{"leaf": False, "feature": 0, "threshold": 2.5, "left": ..., "right": ...}
                                                 at most 2.5  above it
```

`predict_tree(tree, input)` returns the prediction for each row, $(N,)$. A row goes down from the top until it reaches a leaf.

The starter brings `gini_impurity(labels)` and `information_gain(parent, left, right)` along.

### Example

A label of 1 needs both features to be large. No single question can find that, but two can.

```python
X = np.array([[1.0, 1.0], [1.0, 5.0], [6.0, 1.0], [6.0, 5.0], [7.0, 5.0]])
y = np.array([0, 0, 0, 1, 1])
print(find_best_split(X, y))
tree = build_tree(X, y, max_depth=2)
print(tree["feature"], tree["left"], tree["right"]["feature"])
print(predict_tree(tree, np.array([[9.0, 9.0], [9.0, 0.0]])))
```

```text output
(0, 3.5, 0.21333333333333332)
0 {'leaf': True, 'prediction': 0} 1
[1 0]
```

### Rules

- The thresholds to try for a feature are the midpoints between neighbors among its different values, sorted. For the values 1, 4, 4, 6 they are 2.5 and 5.
- If several questions have the same gain, take the first feature, and in it the lowest threshold. Rounding can make equal gains differ in their last digits: a later question only wins if it gains more than `1e-12` more, and a gain below that counts as none.
- `build_tree` makes a leaf when `max_depth` is 0, when all labels are the same, or when no question gains anything. Each question below the top uses up one level of depth.
- A leaf predicts the most frequent label of its rows, and among equally frequent ones the smallest.

### Hints

<details>
<summary>Hint 1: all questions</summary>

Two loops, over the features and over their thresholds, are fine. `np.unique` sorts and removes the doubles at once. How do you get all midpoints of a sorted array with two slices?

</details>

<details>
<summary>Hint 2: who goes left</summary>

`mask = input[:, feature] <= threshold` says it for all rows. `labels[mask]` and `labels[~mask]` are the two groups. You need the same mask again when you build the two subtrees.

</details>

<details>
<summary>Hint 3: a function that calls itself</summary>

`build_tree` first asks whether it is done, and returns a leaf if so. Otherwise it returns a dict whose `left` and `right` are two calls of itself, with fewer rows and one level less.

</details>

## Theory

### Why midpoints are enough

Any threshold between two neighboring values sends the same rows to the left, so all of them have the same gain. With $m$ different values there are only $m - 1$ different questions. The midpoint is a guess about rows that were not seen yet: the border lies as far as possible from what is known on both sides. It also makes sure that both groups have at least one row.

### Greedy, and what that costs

At each node the tree takes what is best right now. It never asks for a question that gains nothing by itself but prepares a good one. With the labels of "exactly one of the two features is large", every first question leaves both groups half and half. The gain is 0, and the tree gives up, although two questions would solve it. Trying all trees would find the solution, but their number grows beyond any computer with the depth. In real data, some first question almost always gains a little, by chance if by nothing else.

## Explanation

The comparison `gain > best + 1e-12` keeps the first of several equal questions, because a later one has to be better, not as good.

Of three reasons to stop, the last one is forgotten most often. If two rows have the same features and different labels, no question can separate them, however deep the tree may be. Without that reason, the function would divide the group into all and nothing, forever.

This search looks at all rows again for each threshold, which takes on the order of $N^2$ steps for a feature. Libraries sort the rows once and move the border along: one row goes from the right group to the left, and the counts change by one. After the sorting, that is $N$ steps. The trees are the same.

## Afterwards

<details>
<summary>Which thresholds does a tree have to try for a feature with five different values?</summary>

Four, one between each two neighbors. Any other threshold divides the rows in the same way as one of these.

</details>

<details>
<summary>What does it mean that a decision tree is grown greedily?</summary>

At each node it takes the question that gains most at once, and it never comes back to that choice. A question that would only pay off later is not found.

</details>

<details>
<summary>When does a branch of the tree end?</summary>

When all its rows have the same label, when the depth is used up, or when no question makes the groups less mixed.

</details>
