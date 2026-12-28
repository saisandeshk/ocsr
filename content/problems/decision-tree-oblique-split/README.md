---
name: decision-tree-oblique-split
title: One slanted question instead of a staircase (oblique split)
tags: [decision-trees, geometry]
difficulty: Intermediate
---

## Statement

A decision tree asks about one column at a time, so its borders run along the axes. If the true border is slanted, such as "income minus rent above 1000", the tree has to build a staircase: many questions, each cutting off a small corner.

An *oblique* split asks about a mix of all columns:

$$x \cdot w \le t$$

Finding the best $w$ is hard. A way that is short, and works for a few columns, is to try many random directions. And for a fixed direction, the best threshold can be found with what you have already: $x \cdot w$ is a new column.

- `oblique_gain(X, labels, w, threshold)` returns the gain of one such question as a `float`. Rows with $x \cdot w$ at most the threshold go left. `X` is $(N, D)$, `labels` is $(N,)$, and `w` is $(D,)$.
- `best_direction(X, labels, directions)` returns `(w, threshold, gain)` for the best question among all rows $w$ of `directions`, $(M, D)$, and all thresholds.

The starter brings `information_gain(parent, left, right)` and `find_best_split(input, labels)` along. The second returns `(feature, threshold, gain)` for the best question about a single column, or `None`. `straight_tree` in the starter grows an ordinary tree and says how often it is right on new rows.

### Example

The border is the diagonal $x_1 + x_2 = 1$. With 200 rows, the ordinary tree is right in 93 % of new cases at best, whatever its depth. A single slanted question does better.

```python
rng = np.random.default_rng(0)
X, X_new = rng.random((200, 2)), rng.random((2000, 2))
y, y_new = (X.sum(axis=1) > 1).astype(int), (X_new.sum(axis=1) > 1).astype(int)
for depth in (1, 2, 4, 20):
    print(depth, straight_tree(X, y, X_new, y_new, depth))
w, threshold, gain = best_direction(X, y, rng.normal(size=(500, 2)))
print((w / np.abs(w).max()).round(2), round(gain, 3))
print(max(np.mean((X_new @ w <= threshold) == (y_new == k)) for k in (0, 1)))
```

```text output
1 0.7215
2 0.853
4 0.909
20 0.9315
[-1.   -0.99] 0.497
0.998
```

### Rules

- `directions` holds no row of zeros. The $w$ that you return is the row as it stands there, with its length.
- If several directions have the same gain, the first one wins. If no question gains anything, return `None`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a table of new columns</summary>

`X @ directions.T` has a row for each example. What stands in its columns?

</details>

<details>
<summary>Hint 2: an old tool</summary>

A question about column $m$ of this table is a slanted question about `X`. Which function looks for the best column and the best threshold at the same time?

</details>

## Theory

### How bad is the staircase?

Take a square with the diagonal as the border. A tree of depth $k$ makes up to $2^k$ rectangles. Along the diagonal there are about $\sqrt{2^k}$ to $2^k$ steps, and half of the area of each step is on the wrong side. To halve the error, one needs twice as many steps, and twice as many leaves.

More leaves need more rows. With 200 rows, there are not enough of them near the border to place all steps. That is why the depth of 20 is not much better than that of 4: it is not the tree that is too small, but the data.

## Explanation

The function is short because a slanted question about old columns is a straight question about a new one. The same trick helps without any new kind of tree: if you suspect that a difference or a ratio matters, [add it as a column](problem-66-polynomial-features). "Income minus rent" is a better remedy than a thousand trees.

Random directions do not go far. In 2 dimensions, 500 of them come within a degree of the best one. In 20 dimensions, most random directions are nearly perpendicular to the one that is needed, and no number that one can afford is enough. Then one *learns* the direction, with a [logistic regression](classification-training-loop) inside each node for example.

Slanted trees are seldom used all the same. Straight questions have advantages that one misses quickly: the units of the columns do not matter, each question can be read aloud, and a [gap](decision-tree-missing-value-split) in one column spoils one question and not all of them. And a [forest](ensembles-bagging) of straight trees smooths the staircase, because each tree puts its steps elsewhere.

## Afterwards

<details>
<summary>What does an ordinary decision tree do with a slanted border?</summary>

It builds a staircase out of questions about single columns. To halve the error, it needs about twice as many leaves.

</details>

<details>
<summary>How do you turn a slanted question into an ordinary one?</summary>

Compute $x \cdot w$ as a new column and ask about it.

</details>

<details>
<summary>Why are random directions of little use with many columns?</summary>

Nearly all of them are almost perpendicular to the direction that is needed.

</details>
