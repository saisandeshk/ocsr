---
name: dl-tensor-views-broadcasting-vectorization
title: Standardize every column at once
tags: [deep-learning, tensor-ops]
difficulty: Beginner
---

## Statement

In a table of houses, one column counts rooms and another square feet. A network that gets such numbers as they are learns slowly, because one step size has to serve both columns. So each column is moved to mean 0 and scaled to standard deviation 1 first.

Write `standardize_columns(arr, eps=1e-8)`. `arr` has the shape `(rows, cols)`, and so has the result:

$$x'_{ij} = \frac{x_{ij} - \mu_j}{\sigma_j + \varepsilon}$$

Here $\mu_j$ and $\sigma_j$ are the mean and the standard deviation of column $j$, taken over all rows:

$$\mu_j = \frac{1}{n} \sum_{i=1}^{n} x_{ij} \qquad \sigma_j = \sqrt{\frac{1}{n} \sum_{i=1}^{n} (x_{ij} - \mu_j)^2}$$

### Example

Three houses with rooms and square feet. Afterwards both columns run over the same range, and the second house is the average one in both.

```python
houses = np.array([[2.0, 800.0], [3.0, 1500.0], [4.0, 2200.0]])
print(standardize_columns(houses).round(3))
```

```text output
[[-1.225 -1.225]
 [ 0.     0.   ]
 [ 1.225  1.225]]
```

### Rules

- Each column has its own mean and standard deviation. The sum of squares is divided by $n$, the number of rows, and not by $n - 1$.
- A column in which all numbers are equal becomes a column of zeros, without `nan` or `inf`.
- No loops, no comprehensions, and no `np.vectorize` or `np.apply_along_axis`.
- `arr` may hold whole numbers, and stays as it was.

### Hints

<details>
<summary>Hint 1: the shape of the means</summary>

A table with 3 rows and 2 columns has 2 means. Along which axis do you have to go to be left with 2 numbers?

</details>

<details>
<summary>Hint 2: from each row</summary>

The means have the shape `(cols,)` and the table `(rows, cols)`. What does NumPy do when you subtract the one from the other?

</details>

<details>
<summary>Hint 3: when nothing varies</summary>

A column of equal numbers has the standard deviation 0. Look at the formula: what stands above the line for such a column, and what does `eps` do below it?

</details>

## Theory

### Why the scale of an input matters

Take one neuron, $y = \sum_j w_j x_j$. By the chain rule, the gradient of the loss for the weight $w_j$ is

$$\frac{\partial L}{\partial w_j} = \frac{\partial L}{\partial y}\, x_j$$

The input stands there as a factor. With 3 rooms and 1,500 square feet, the second weight gets a gradient 500 times as large as the first. A learning rate that suits the first makes the second jump back and forth, and one that is small enough for the second leaves the first where it is. When all inputs have the same scale, one learning rate fits them all.

## Explanation

The statistics are taken along axis 0, the rows, and have the shape `(cols,)`. Broadcasting lines this up with the last axis of the table, so each row loses the same means and is divided by the same deviations.

Axis 1 is the usual mistake. It gives one number for each row, and an error, unless the table is square. For a square table the result is wrong, and nothing says so.

New data is treated with the means and deviations of the training data, never with its own. Otherwise the same house would get other numbers depending on which houses come along with it. That is why `StandardScaler` in scikit-learn has a `fit` and a `transform`. Note that `torch.std` divides by $n - 1$ unless it is told otherwise, and `np.std` by $n$.

## Afterwards

<details>
<summary>`x` has the shape `(rows, cols)`. What does `x - x.mean(axis=1)` do, and when does it go unnoticed?</summary>

It subtracts one mean per row, lined up with the columns. The shapes `(rows, cols)` and `(rows,)` do not fit, except in a square table. There it gives wrong numbers without an error.

</details>

<details>
<summary>With which mean do you standardize the test data?</summary>

With the mean of the training data, and the same for the standard deviation. The network has learned on inputs that were moved and scaled by those numbers.

</details>

<details>
<summary>Why does an input column with large numbers make training hard?</summary>

The gradient of a weight has its input as a factor. Large inputs give large gradients, so no single learning rate suits that weight and the others.

</details>
