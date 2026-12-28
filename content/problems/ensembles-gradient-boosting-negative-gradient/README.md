---
name: ensembles-gradient-boosting-negative-gradient
title: What the next tree should learn
tags: [machine-learning, ensembles, gradient-boosting]
difficulty: Intermediate
---

## Statement

*Boosting* grows its trees one after the other, and each of them looks only at what the others have got wrong. After some trees, every row has a prediction $f$. In which direction would it have to move, and how strongly, so that its loss falls? The next tree is not trained on the targets but on these moves.

The answer is the *negative gradient*, $-\frac{\partial L}{\partial f}$, computed for each row by itself. Its form depends on the loss:

| `loss` | $L$ for a target $y$ and a prediction $f$ |
| --- | --- |
| `"squared"` | $\frac{1}{2}(y - f)^2$ |
| `"absolute"` | $\lvert y - f \rvert$ |
| `"logistic"` | $-y \ln p - (1 - y) \ln(1 - p)$ with $p = \frac{1}{1 + e^{-f}}$, and $y$ is 0 or 1 |

Write two functions.

`negative_gradient(targets, predictions, loss="squared")` returns the moves, $(N,)$.

`fit_tree_to_negative_gradient(input, targets, predictions, max_depth, loss="squared")` grows a tree that predicts them from the features, and returns it. The starter brings `build_regression_tree(input, targets, max_depth)` along.

### Example

The last row is far off. With the squared error it pulls with its full distance, with the absolute error no more than any other row.

```python
y, f = np.array([3.0, -1.0, 2.0, 500.0]), np.array([1.0, -1.0, 5.0, 0.0])
print(negative_gradient(y, f))
print(negative_gradient(y, f, "absolute"))
y, f = np.array([1, 0, 1]), np.array([0.0, 0.0, 2.0])
print(negative_gradient(y, f, "logistic").round(3))
```

```text output
[  2.   0.  -3. 500.]
[ 1.  0. -1.  1.]
[ 0.5   -0.5    0.119]
```

### Rules

- Where the prediction is exactly right, the absolute error has a kink and no derivative. Return 0 there.
- An unknown `loss` raises a `ValueError`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: by which variable</summary>

The derivative is taken by the prediction $f$, not by the target. For the squared error, that brings out a minus sign, and the negative gradient has another one.

</details>

<details>
<summary>Hint 2: only a direction</summary>

$\lvert y - f \rvert$ falls by 1 for each step of 1 towards the target, no matter how far it is. Which NumPy function returns 1, 0 or -1 for a number?

</details>

<details>
<summary>Hint 3: the logistic loss</summary>

You need two facts. The derivative of $p$ by $f$ is $p(1 - p)$. And the derivative of the loss by $p$ is $-\frac{y}{p} + \frac{1 - y}{1 - p}$. Multiply, and see what is left for $y = 1$ and for $y = 0$.

</details>

## Theory

### Gradient descent, but on predictions

In [gradient descent](dl-training-sgd), the parameters of a model take a small step against the gradient. Here the $N$ predictions themselves take the place of the parameters. For the training rows it would be enough to add the moves to them. But a new row has no move, since nobody knows its target. So a tree learns the moves from the features, and it knows a move for every row, new ones too. Adding the tree is one step of the descent.

### What the three have in common

For the squared and the logistic loss, the move is *target minus prediction*: $y - f$, and $y - p$. The absolute error only keeps the sign of it. A row with a wrong target, say 500 in place of 5, bends every tree with the squared error. With the absolute error it has the same single vote as all others.

## Explanation

For the squared error, the move is the residual, and people often say that boosting "fits the residuals". This is true for this loss only. With the gradient in its place, the same program learns to predict numbers, medians or probabilities. Only the first function changes.

The $\frac{1}{2}$ in the squared loss cancels the 2 of its derivative. Without it all moves would be twice as large, which would be the same as a learning rate twice as large.

In scikit-learn, `GradientBoostingRegressor` takes `loss="squared_error"`, `"absolute_error"` or `"huber"`, which is squared near the target and absolute far away. For the absolute error it does one thing more: when the tree is grown, each leaf gets the median of the distances of its rows, because the mean of some signs says nothing about how far to go.

## Afterwards

<details>
<summary>What does the next tree in gradient boosting learn?</summary>

The negative gradient of the loss by the prediction, for each row: in which direction, and how strongly, its prediction should move.

</details>

<details>
<summary>For which loss is the negative gradient the residual, target minus prediction?</summary>

For half the squared error. For the logistic loss it is the target minus the predicted probability, and for the absolute error only the sign of the residual.

</details>

<details>
<summary>Why is a tree needed, if the moves of all rows are known?</summary>

They are known for the training rows only. The tree learns them from the features, so it has a move for new rows as well.

</details>
