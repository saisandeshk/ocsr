---
name: ensembles-newton-leaf-weights
title: How far should a leaf go?
tags: [machine-learning, ensembles, gradient-boosting]
difficulty: Intermediate
---

## Statement

In [gradient boosting](ensembles-full-boosting-loop) each tree learns in which direction the predictions should move. The gradient says how steep the loss is at a row, but not how soon it becomes flat again. XGBoost also uses the second derivative, the curvature. With both, a leaf can work out for itself how far to go, and a tree can compute what a question is worth without looking at the rows again.

Take the logistic loss. A row has a label $y$, 0 or 1, and a score $f$, and $p = \frac{1}{1 + e^{-f}}$ is the predicted probability. The first and second derivative by $f$ are

$$g = p - y, \qquad h = p(1 - p)$$

Write three functions.

`logistic_grad_hess(y, raw)` returns the pair `(g, h)`, two arrays of the shape $(N,)$. `raw` holds the scores.

`leaf_weight(G, H, lam)` returns the value of a leaf. $G$ is the sum of $g$ over its rows, $H$ the sum of $h$, and $\lambda$ a penalty for large values:

$$w = -\frac{G}{H + \lambda}$$

`split_gain(G_L, H_L, G_R, H_R, lam, gamma)` returns by how much the loss falls when a leaf is divided into a left and a right one. $\gamma$ is the price of the additional leaf, and $G$ and $H$ are the sums over both sides:

$$\frac{1}{2}\left(\frac{G_L^2}{H_L + \lambda} + \frac{G_R^2}{H_R + \lambda} - \frac{G^2}{H + \lambda}\right) - \gamma$$

### Example

Four rows, three of them with the label 1, all with the score 0. Without a penalty, the leaf would go to 1. With $\lambda = 1$ it goes half as far. A question that separates the labels is worth it at a low price.

```python
g, h = logistic_grad_hess(np.array([1, 1, 1, 0]), np.zeros(4))
print(g, h)
print(leaf_weight(g.sum(), h.sum(), lam=1.0))
gain = split_gain(g[:3].sum(), h[:3].sum(), g[3], h[3], lam=1.0, gamma=0.1)
print(round(gain, 3))
```

```text output
[-0.5 -0.5 -0.5  0.5] [0.25 0.25 0.25 0.25]
0.5
0.393
```

### Rules

- `lam` has to be above 0, otherwise raise a `ValueError` in the second and the third function.
- `y` may only hold 0 and 1, otherwise raise a `ValueError` in the first.
- The scores can be large. For a score of -1000 there must be no warning and no `nan`.

### Hints

<details>
<summary>Hint 1: a large score</summary>

`np.exp(-raw)` becomes infinite for a score of -1000. Which form of the sigmoid has $e^{f}$ in it, and works there? You can choose between the two at each place, or limit the exponent to a range in which nothing changes any more.

</details>

<details>
<summary>Hint 2: three times the same term</summary>

The gain has the term $\frac{G^2}{H + \lambda}$ three times: for the left side, for the right side, and for both together. A small helper function makes the line readable.

</details>

## Theory

### Where the leaf value comes from

If all rows of a leaf move by the same $w$, the loss changes. Near the present scores it can be described by a parabola, with the first and the second derivative of each row, and the penalty $\frac{\lambda}{2} w^2$ on top:

$$\sum_n \left(g_n w + \tfrac{1}{2} h_n w^2\right) + \tfrac{1}{2} \lambda w^2 = G w + \tfrac{1}{2}(H + \lambda) w^2$$

A parabola has its lowest point where the derivative $G + (H + \lambda) w$ is 0, which gives $w$. This is a step of Newton's method. At that point the loss has fallen by $\frac{1}{2} \frac{G^2}{H + \lambda}$. A question is worth what its two sides save, minus what the undivided leaf would have saved.

### What the penalty does

$H$ measures how much a leaf knows. A leaf with two rows has a small $H$, and $\lambda$ pulls its value strongly towards 0. For one with a thousand rows, $\lambda$ hardly counts. So the leaves that could be accidents are the ones that are held back.

## Explanation

For rows of which the model is sure, $p$ is near 0 or 1 and $h$ near 0. They add little to $H$. XGBoost has a limit for it, `min_child_weight`: a side with too small an $H$ is not allowed, even if it has many rows.

With the squared error, $h = 1$ for every row, so $H$ is the number of rows. For $\lambda = 0$, the leaf value is then the mean of the residuals, and the gain is the reduction of the variance times half the number of rows. The formulas here contain the [tree for numbers](decision-trees-regression-trees) as a special case.

The gain can be negative, and then the question is not asked. Without $\lambda$ and $\gamma$ that would never happen.

## Afterwards

<details>
<summary>What does the second derivative tell a leaf that the first does not?</summary>

How soon the loss becomes flat again, and so how far to go. The first one says only in which direction the loss falls, and how steeply at this point.

</details>

<details>
<summary>What is the value of a leaf in XGBoost?</summary>

$-G / (H + \lambda)$: the sum of the gradients by the sum of the second derivatives plus the penalty, with the opposite sign.

</details>

<details>
<summary>Which leaves does the penalty hold back most?</summary>

Those with a small $H$: few rows, or rows about which the model is already sure.

</details>
