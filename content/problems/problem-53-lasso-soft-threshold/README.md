---
name: problem-53-lasso-soft-threshold
title: Why the lasso throws features out
tags: [regression, regularization, feature-selection, optimization]
difficulty: Intermediate
---

## Statement

You have 200 columns and suspect that 5 of them matter. [Ridge regression](regularized-linear-models-ridge-regression) makes all 200 weights small and none of them 0. The lasso penalizes the sum of their absolute values, and most weights become exactly 0:

$$L(w) = \frac{1}{2N} \lVert y - Xw \rVert^2 + \lambda \sum_j |w_j|$$

There is no formula for the best $w$, but there is one for a single weight when all others are held fixed. Let $r_j = y - \sum_{i \ne j} x_i w_i$ be what the other columns leave unexplained. Then

$$w_j = \frac{S\left(\frac{1}{N} x_j \cdot r_j,\; \lambda\right)}{\frac{1}{N} x_j \cdot x_j} \qquad\text{with}\qquad S(z, t) = \begin{cases} z - t & z > t \\ 0 & |z| \le t \\ z + t & z < -t \end{cases}$$

$S$ is called soft thresholding: it moves a number toward 0 by $t$, and what is closer than $t$ becomes 0.

- `soft_threshold(z, t)` works on a number or on an array of any shape.
- `lasso(X, y, reg, sweeps)` starts with $w = 0$ and goes `sweeps` times through all columns from the first to the last. It sets each weight to the formula, always with the newest values of the others. `X` is `(N, d)`, `y` is `(N,)`, and it returns $w$, `(d,)`.

### Example

Only columns 0 and 2 were used to make `y`. The lasso finds this, and makes both weights a little too small. The others are 0, and not only nearly.

```python
print(soft_threshold(np.array([-3.0, -0.5, 0.2, 2.0]), 1.0))
rng = np.random.default_rng(0)
X = rng.normal(size=(100, 6))
y = 3 * X[:, 0] - 2 * X[:, 2] + 0.1 * rng.normal(size=100)
print(lasso(X, y, reg=0.2, sweeps=50).round(3))
```

```text output
[-2.  0.  0.  1.]
[ 2.799  0.    -1.798  0.     0.     0.   ]
```

### Rules

- There is no shift $b$: assume that the columns and `y` have the mean 0.
- A column of zeros gets the weight 0, without a warning.
- `X` and `y` stay as they are.

### Hints

<details>
<summary>Hint 1: sign and size</summary>

The size of the result is $|z| - t$, or 0 if that is negative. What happens with the sign?

</details>

<details>
<summary>Hint 2: do not start from the beginning each time</summary>

Keep the residual $y - Xw$ of all columns. How do you get $r_j$ from it with a single column? And how does the residual change when $w_j$ does?

</details>

## Theory

### Where the zero comes from

For one weight, the loss is a parabola plus $\lambda |w_j|$. The second term has the slope $+\lambda$ on the right side of 0 and $-\lambda$ on the left. At $w_j = 0$, let the parabola pull to the right with the strength $z = \frac{1}{N} x_j \cdot r_j$. If $z < \lambda$, the penalty pulls back harder, and the weight does not leave 0. Only what exceeds $\lambda$ is left to move it, so $z - \lambda$ stands in the formula.

The penalty of ridge regression is $\frac{\lambda}{2} w_j^2$, with the slope $\lambda w_j$. At 0 this slope is 0. It has nothing to hold against any pull, however small, and so no weight stays there.

## Explanation

`np.clip(z, -t, t)` is the part of $z$ that the penalty eats up. What is left after subtracting it is the result, for both signs at once.

`residual` is updated with one column at a time, so a whole sweep costs as much as one product $Xw$. Computing $y - Xw$ anew for every weight would cost $d$ times as much.

Each step finds the best value of one weight exactly, so the loss never goes up and there is no learning rate to choose. For most functions, going along one axis after another can get stuck in a corner. Here it cannot, because the corners lie along the axes: the penalty is a sum with one term per weight.

The weights that stay are too small by about $\lambda$. If you care about their size, use the lasso to choose the columns and fit those again without a penalty. And if two columns say nearly the same, the lasso takes one of them, more or less by chance. The [elastic net](problem-54-elastic-net-penalty) shares the work between them.

A $\lambda$ of $\max_j |\frac{1}{N} x_j \cdot y|$ or more makes all weights 0. Programs begin there and lower it step by step. `Lasso` of scikit-learn has the same loss, with `alpha` for $\lambda$, and the same method inside.

## Afterwards

<details>
<summary>Why does the lasso make weights exactly 0, and ridge regression not?</summary>

The slope of |w| at 0 is as strong as anywhere else, so a weak pull cannot move the weight away. The slope of w² vanishes at 0.

</details>

<details>
<summary>What does soft thresholding do with a number?</summary>

It moves it toward 0 by a fixed amount. What is closer to 0 than that becomes 0.

</details>

<details>
<summary>Why are the weights of the lasso too small, and what does one do about it?</summary>

The penalty pulls each of them by λ toward 0. One uses the lasso to choose columns and fits those again without a penalty.

</details>
