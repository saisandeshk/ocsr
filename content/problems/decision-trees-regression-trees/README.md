---
name: decision-trees-regression-trees
title: A tree that predicts numbers
tags: [machine-learning, decision-trees, regression]
difficulty: Intermediate
---

## Statement

The price of a house is no label, and no two houses in a group may have the same one. A tree can predict it all the same. Two things change compared to the [tree for labels](decision-trees-best-split-minimal-tree): a leaf predicts the *mean* of its rows, and a group is good when its numbers lie close together. How far apart they are is said by the variance, the mean squared distance from the mean $\bar{y}$:

$$\text{Var}(y) = \frac{1}{N} \sum_{n} (y_n - \bar{y})^2$$

Write four functions.

`variance(targets)` returns the variance of an array $(N,)$ as a `float`.

`variance_reduction(parent_targets, left_targets, right_targets)` returns the variance before the question, minus the mean of the variances of the two groups, each weighted by its share of the rows.

`find_best_regression_split(input, targets)` returns `(feature, threshold, reduction)` for the question with the largest reduction, or `None`. The thresholds are the midpoints between neighboring values of a feature, and rows with a value of at most the threshold go left.

`build_regression_tree(input, targets, max_depth)` returns the tree in the same form as before, with a `float` as the `prediction` of a leaf.

The starter brings `predict_regression_tree(tree, input)`, the walk from the top to a leaf.

### Example

A step. One question finds it, and the leaves predict the height on both sides.

```python
X = np.array([[1.0], [2.0], [3.0], [4.0]])
y = np.array([1.0, 3.0, 10.0, 12.0])
print(variance(y), variance_reduction(y, y[:2], y[2:]))
print(find_best_regression_split(X, y))
tree = build_regression_tree(X, y, max_depth=1)
print(tree["left"], tree["right"])
```

```text output
21.25 20.25
(0, 2.5, 20.25)
{'leaf': True, 'prediction': 2.0} {'leaf': True, 'prediction': 11.0}
```

### Rules

- The variance of an empty group is 0.
- If several questions have the same reduction, take the first feature, and in it the lowest threshold. A later question only wins if it reduces the variance by more than `1e-12` more, and a reduction below that counts as none.
- `build_regression_tree` makes a leaf when `max_depth` is 0 or when no question reduces the variance.

### Hints

<details>
<summary>Hint 1: what is the same as before</summary>

Put the tree for labels beside this one. The loops over features and thresholds, the mask, and the function that calls itself stay as they are. Which two lines are different?

</details>

<details>
<summary>Hint 2: a group with equal numbers</summary>

For the tree for labels, a pure group was a case of its own. Here such a group has the variance 0. What does `find_best_regression_split` say about it?

</details>

<details>
<summary>Hint 3: an empty array</summary>

`np.var` of an empty array gives `nan` and a warning. Look at the length first.

</details>

## Theory

### Why the mean, and why the variance

A leaf says one number $c$ for all of its rows. The squared error is $\sum_n (y_n - c)^2$, and its derivative by $c$ is $-2 \sum_n (y_n - c)$. It is 0 when $c$ is the mean. With this best $c$, the mean squared error of the leaf *is* the variance of its rows.

So the reduction of the variance is the reduction of the squared error on the training rows: each question is the one after which the tree is wrong by least. The Gini impurity plays the same part for labels.

### What it looks like

The prediction of a tree is a staircase. Between two thresholds it does not change at all, and beyond the outermost row it stays at the last step forever. A tree that has seen houses of up to 300 square meters predicts the same for 300 and for 3,000. A line would go on.

## Explanation

Only two lines differ from the tree for labels: the measure in the search, and what a leaf predicts. This is why libraries have one program for both and take the measure as an argument, `criterion="squared_error"` in scikit-learn.

`np.var` computes the mean first and then goes through the rows again, for each threshold. As with labels, the rows can be sorted once and the border moved along. The variance follows from three running sums: the number of rows, the sum of $y$ and the sum of $y^2$, since $\text{Var}(y) = \overline{y^2} - \bar{y}^2$.

The variance is not in the units of $y$, but in their square. That does no harm here, since it is only compared with other variances.

## Afterwards

<details>
<summary>What does a leaf of a regression tree predict, and why this?</summary>

The mean of its training rows. No other number has a smaller squared error on them.

</details>

<details>
<summary>What does a regression tree predict for inputs far outside of what it has seen?</summary>

The same as at the edge of the training data. Its prediction is a staircase, and the last step goes on forever.

</details>

<details>
<summary>What takes the place of the Gini impurity when the target is a number?</summary>

The variance of the group, which is the mean squared error of predicting its mean.

</details>
