---
name: regularized-linear-models-normal-equation
title: The best line without a loop
tags: [machine-learning, linear-regression, linear-algebra]
difficulty: Intermediate
---

## Statement

For a linear model with the squared error, you need no [gradient descent](linear-regression-gd-step). The loss is a bowl with a single lowest point, and at that point all derivatives are 0. This gives as many linear equations as there are weights, and a computer solves them in one go.

Write `closed_form_linear_regression(input, target)`. `input` has the shape $(N, D)$ and `target` $(N,)$. Return the pair `(weight, bias)` with the shapes $(1, D)$ and $(1,)$ for which the squared error of $\hat{y} = X w + b$ is smallest.

The bias is found together with the weights. Add a feature to every example that is always 1. The weight of this feature is the bias.

```text
X with a column of ones          y

[ 1.0   3.0   1 ]              [ 6 ]       w1   w2   b
[ 2.0   0.0   1 ]              [ 4 ]
[ 0.0   1.0   1 ]              [ 3 ]
```

### Example

Four points on the line $2x + 3$. Then the same points with a second feature that is always twice the first one. There are now many equally good answers, and the function returns one of them.

```python
x, y = np.array([[1.0], [2.0], [3.0], [4.0]]), np.array([5.0, 7.0, 9.0, 11.0])
weight, bias = closed_form_linear_regression(x, y)
print(weight.round(6), bias.round(6))
weight, bias = closed_form_linear_regression(np.hstack([x, 2 * x]), y)
print(weight.round(6), bias.round(6))
```

```text output
[[2.]] [3.]
[[0.4 0.8]] [3.]
```

### Rules

- The function works if features depend on each other, or if there are fewer examples than weights. If several answers are equally good, return the one for which the sum of all squares, $\sum w_d^2 + b^2$, is smallest.
- `input` and `target` are not changed.

### Hints

<details>
<summary>Hint 1: the equations</summary>

With the column of ones in $X$, the derivatives are 0 when $X^\top X \theta = X^\top y$. In the second part of the example, look at $X^\top X$. Can you divide by it?

</details>

<details>
<summary>Hint 2: a function that also copes with that</summary>

`np.linalg.inv` and `np.linalg.solve` need equations with exactly one answer. NumPy has a function that takes $X$ and $y$ themselves, and finds the vector with the smallest squared error. Its name is short for *least squares*.

</details>

<details>
<summary>Hint 3: taking the result apart</summary>

The solution has $D + 1$ numbers, the bias at the end. Mind the shapes that are asked for: `theta[:-1]` has one axis, and the weights need two.

</details>

## Theory

### Where the equations come from

The [gradient](linear-regression-mse-gradient) by all weights is $\frac{2}{N} X^\top (X\theta - y)$. Set it to 0:

$$X^\top X\, \theta = X^\top y$$

These are the *normal equations*. The name comes from geometry, where *normal* means *at a right angle*. $X\theta$ runs through everything that the columns of $X$ can reach, a plane in the space of all $N$ examples. The point of this plane that is nearest to $y$ lies straight below it, and the rest, $y - X\theta$, stands at a right angle on every column.

### When there are many answers

If one feature is twice another, then a little more of the one and half as much less of the other changes no prediction. $X^\top X$ has no inverse then. The predictions are still unique, only the weights are not. Among all answers, the *pseudoinverse* gives the shortest one.

### Why gradient descent all the same

Building $X^\top X$ takes on the order of $N D^2$ steps, and solving $D^3$. For a hundred features this is nothing. For a million it cannot be done. And as soon as the model is no longer linear, the equations cannot be solved at all.

## Explanation

`np.linalg.lstsq(X, y, rcond=None)` works with $X$ itself, never with $X^\top X$. This matters even when an inverse exists. The product squares what is badly balanced in $X$: if $X$ loses 6 of the 16 digits, $X^\top X$ loses 12. `np.linalg.pinv(X) @ y` gives the same answer and is slower.

A tempting formula is `np.linalg.inv(X.T @ X) @ X.T @ y`, as it stands in books. With a doubled feature it either stops with an error or, worse, returns weights such as $10^{15}$, because rounding has made the matrix *almost* invertible.

Scikit-learn's `LinearRegression` calls the same routine. It subtracts the means first in place of a column of ones, which has the effect that only $\sum w_d^2$ is made small, without the bias.

## Afterwards

<details>
<summary>What do the normal equations say in one sentence?</summary>

At the best fit, what the model cannot explain stands at a right angle on every feature: $X^\top (y - X\theta) = 0$.

</details>

<details>
<summary>Why should one not compute the inverse of $X^\top X$?</summary>

If features depend on each other, it does not exist, or rounding makes it huge. And the product loses twice as many digits as $X$ itself. A least-squares routine works with $X$ directly.

</details>

<details>
<summary>When is gradient descent the better choice for a linear model?</summary>

With very many features, since solving the equations takes on the order of $D^3$ steps, or when the data do not fit into memory at once.

</details>
