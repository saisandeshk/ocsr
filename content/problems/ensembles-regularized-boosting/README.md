---
name: ensembles-regularized-boosting
title: All questions in one pass
tags: [machine-learning, ensembles, gradient-boosting, sorting]
difficulty: Advanced
---

## Statement

To find its best question, a [tree](decision-trees-regression-trees) has gone through all rows again for every threshold so far. With 20,000 rows and as many different values, this makes 400 million looks for one feature. XGBoost needs one pass.

The [formulas](ensembles-newton-leaf-weights) make it possible, because they need nothing but sums. Each row has a gradient $g$ and a second derivative $h$, and a question is worth

$$\frac{1}{2}\left(\frac{G_L^2}{H_L + \lambda} + \frac{G_R^2}{H_R + \lambda} - \frac{G^2}{H + \lambda}\right)$$

where the capital letters are the sums over the left side, the right side, and all rows. Sort the rows by the feature and move the border from left to right. With each step, one row changes sides: its $g$ and $h$ are added on the left and are missing on the right.

```text
value        1      2      2      5      8
g           -3     -1     -2      2      4
sum of g    -3     -4     -6     -4      0
                |      x      |      |
              1.5           3.5    6.5      x: no border between equal values
```

Write two functions.

`find_best_regularized_split(input, gradients, hessians, lam)` returns `(feature, threshold, gain)` for the best question, or `None` if none gains anything. `input` is $(N, D)$, `gradients` and `hessians` are $(N,)$.

`build_regularized_tree(input, gradients, hessians, max_depth, lam)` returns the tree in the usual form. A leaf has the value $-\frac{G}{H + \lambda}$ as its `prediction`.

The starter brings the rest, ready to use: `xgboost_leaf_value`, `xgboost_split_gain`, which computes the worth of one single question the slow way and is good for checking, and the training with it.

### Example

The table above, with $h = 1$ for every row, as it is with the squared error.

```python
X = np.array([[5.0], [2.0], [8.0], [1.0], [2.0]])
g = np.array([2.0, -1.0, 4.0, -3.0, -2.0])
h = np.ones(5)
print(find_best_regularized_split(X, g, h, lam=1.0))
tree = build_regularized_tree(X, g, h, max_depth=1, lam=1.0)
print(tree["left"], tree["right"])
```

```text output
(0, 3.5, 10.5)
{'leaf': True, 'prediction': 1.5} {'leaf': True, 'prediction': -2.0}
```

### Rules

- The thresholds are the midpoints between neighbors among the different values of a feature. Rows with equal values always go to the same side.
- If several questions are equally good, take the first feature, and in it the lowest threshold. Differences below `1e-12` are rounding errors, and a gain below that counts as none.
- `build_regularized_tree` makes a leaf when `max_depth` is 0 or when no question gains anything.
- A feature with 12,000 different values takes less than half a second. For this you have to carry the sums along.

### Hints

<details>
<summary>Hint 1: the sums on the left</summary>

`order = np.argsort(column)` tells in which order the rows come. What is `np.cumsum(gradients[order])`? Its last entry is the sum of all rows. Is there a border behind the last row?

</details>

<details>
<summary>Hint 2: the sums on the right</summary>

You need not add up anything for them. What is left when you take the left side from everything?

</details>

<details>
<summary>Hint 3: borders that do not exist</summary>

You can compute the gain for all $N - 1$ places between two rows at once, as one array. Some of these places lie between equal values. Set their gain to $-\infty$ before you look for the largest.

</details>

## Theory

### What it costs

The slow way takes $N$ looks for each of up to $N$ thresholds, on the order of $N^2$. In one pass there are two parts: the sorting, on the order of $N \log N$, and then $N$ steps. For 20,000 rows this is a few thousandths of a second in place of some seconds. A boosted model asks for the best question thousands of times, so this decides whether it can be trained at all.

### Why it works for these formulas

A sum can be kept up to date when one row comes or goes. So can everything that follows from sums, such as a mean, a variance or a Gini impurity. The median cannot, since a single row may change it in a way that no sum knows about. Trees for the absolute error, which need medians, are much slower for this reason.

## Explanation

`cumsum` carries the sums along without a loop in Python, and the gains of all borders come from a single line of arithmetic.

The borders between equal values are what goes wrong most often. In the table, the place between the two rows with the value 2 has a gain like every other. But no threshold can part them, and a tree that takes it sends both rows to the same side and gets sums that nobody has computed.

$\lambda$ makes the values of small leaves cautious, and it makes questions that split off a few rows worth less. With $\lambda = 0$ and $h = 1$ you get the ordinary tree for numbers back.

XGBoost sorts each feature once at the beginning and keeps the order for all trees. In each node it goes through that order and picks the rows that are there. For very large data it does not try all borders any more, but a [few hundred](ensembles-histogram-boosting).

## Afterwards

<details>
<summary>How can the best threshold for a feature be found without going through all rows for each one?</summary>

Sort the rows by the feature, and carry the sums of the left side along while the border moves. The right side is everything minus the left one.

</details>

<details>
<summary>What do you have to look out for when rows have the same value?</summary>

No threshold can come between them. The places between equal values have to be left out.

</details>

<details>
<summary>What does finding the best question cost for a feature with N rows?</summary>

On the order of $N \log N$ for the sorting and $N$ for the pass. Trying each threshold by itself costs on the order of $N^2$.

</details>
