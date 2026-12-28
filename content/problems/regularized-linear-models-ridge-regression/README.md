---
name: regularized-linear-models-ridge-regression
title: Hold the weights back (ridge regression)
tags: [machine-learning, linear-regression, regularization]
difficulty: Intermediate
---

## Statement

If two features say nearly the same, the [best line](regularized-linear-models-normal-equation) becomes absurd. It may give one of them the weight 7.4 and the other $-5.4$, although both should have 1. On the training data the two almost cancel. On new data they do not. *Ridge regression* asks for a small error and for small weights at the same time:

$$\sum_n (\hat{y}_n - y_n)^2 + \alpha \sum_d w_d^2$$

The number $\alpha$ is the price of large weights. The bias is not in the second sum: it only says at which height the data lie, and there is no reason to pull that towards 0.

Write `ridge_regression_closed_form(input, target, alpha=1.0)`. `input` is $(N, D)$ and `target` $(N,)$. Return `(weight, bias)` with the shapes $(1, D)$ and $(1,)$ for which this sum is smallest.

### Example

The target is the sum of two features that are almost equal, with a little noise. Without a price, the weights run away in opposite directions. A small price brings them back to 1.

```python
rng = np.random.default_rng(0)
a = rng.normal(size=30)
b = a + rng.normal(scale=0.01, size=30)
X, y = np.column_stack([a, b]), a + b + rng.normal(scale=0.3, size=30)
for alpha in (0.0, 0.1, 10.0):
    print(alpha, ridge_regression_closed_form(X, y, alpha)[0].round(2))
```

```text output
0.0 [[-5.37  7.44]]
0.1 [[0.95 1.09]]
10.0 [[0.81 0.81]]
```

### Rules

- The bias is not held back. If you add 1000 to all targets, the bias grows by 1000 and the weights stay as they are.
- `alpha` is 0 or larger. For an `alpha` above 0, the function works even if features depend on each other.
- `input` and `target` are not changed.

### Hints

<details>
<summary>Hint 1: the equations with a price</summary>

Set the derivative to 0 again. The price adds $2 \alpha w$ to it. So $\alpha$ comes to $X^\top X$, and only to the numbers on its diagonal. Why there?

</details>

<details>
<summary>Hint 2: the bias stands in line with the others</summary>

With a column of ones, the bias is the last weight, and the last number on the diagonal belongs to it. What do you have to add there?

</details>

<details>
<summary>Hint 3: another way</summary>

Subtract the mean from each feature and from the targets. The best line then goes through 0 and needs no bias. You can get it at the end from the means and the weights.

</details>

## Theory

### Why it helps

If two features are almost equal, a change of $+t$ in one weight and $-t$ in the other hardly changes the error. The bowl of the loss is a long, flat valley in this direction, and a little noise decides where in it the lowest point lies. The price adds $\alpha w^2$ in every direction, a round bowl. The valley becomes a valley with a clear lowest point, and noise can move it only a little.

In numbers: along a direction in which the data vary by $s$ (the sum of squares), ridge regression multiplies the answer of the plain one by

$$\frac{s}{s + \alpha}$$

Directions in which the data vary a lot stay as they are. Those in which they hardly vary, and where we know little, go to 0.

### The price of the price

The weights are now systematically too small, as the last line of the example shows. One accepts a small error of a known kind to get rid of a large random one. The right $\alpha$ is the one that does best on data that were set aside.

## Explanation

`np.linalg.solve(A, b)` solves the equations without the inverse. It is faster and more accurate than `np.linalg.inv(A) @ b`. For an $\alpha$ above 0 the equations always have exactly one answer, since the diagonal lifts every direction above 0.

If the bias is held back too, everything looks fine as long as the targets lie around 0. For targets around 1000, the bias comes out too small, and the weights are bent to make up for it. This is the mistake that people find only in production.

A price on the weights only makes sense if the features have the same scale. A length in millimeters has a weight a thousand times smaller than the same length in meters, and hardly pays anything. So features are standardized first. In scikit-learn this is `make_pipeline(StandardScaler(), Ridge(alpha=1.0))`. For neural networks, the same idea is called weight decay.

## Afterwards

<details>
<summary>What does ridge regression make small, beside the error?</summary>

The sum of the squared weights, times $\alpha$. The bias is not part of it.

</details>

<details>
<summary>Two features are almost equal. What goes wrong without ridge, and why does it help?</summary>

The weights become huge with opposite signs, because their difference hardly changes the error and noise decides it. The price on large weights settles the question in favor of small, similar ones.

</details>

<details>
<summary>Why must features have the same scale before ridge regression?</summary>

The size of a weight depends on the unit of its feature. In small units the weight is small and pays almost nothing, in large units it is held back strongly.

</details>
