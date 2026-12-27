---
name: problem-46-linear-regression-normal-equation
title: A line is not the only thing that is linear
tags: [math, least-squares, regression]
difficulty: Intermediate
---

## Statement

The temperature over the year is no straight line. Linear regression can fit it all the same. "Linear" says only that the unknown weights are not multiplied with each other. What they stand in front of may be any function:

$$\hat y(x) = w_1 f_1(x) + w_2 f_2(x) + \dots + w_K f_K(x)$$

Put the values of the functions into a table with a row for each measurement and a column for each function, $a_{nk} = f_k(x_n)$. The best weights, those with the smallest sum of squared errors, solve the *normal equation*

$$A^\top A\, w = A^\top y$$

Write two functions.

`fit(functions, x, y)` returns the weights, $(K,)$. `functions` is a list of $K$ functions that take an array and return one of the same shape, or a single number. `x` and `y` are $(N,)$.

`curve(functions, w, x)` returns the values $\hat y$ for new `x`, $(M,)$.

### Example

Twelve monthly means. A mean, a cosine and a sine with a period of a year fit them. The second and the third weight together say that the year swings by 9.5 degrees to each side.

```python
month = np.arange(12)
degrees = np.array([1, 2, 6, 10, 15, 18, 20, 19, 15, 10, 5, 2])
turn = 2 * np.pi / 12
functions = [lambda t: 1, lambda t: np.cos(turn * t), lambda t: np.sin(turn * t)]
w = fit(functions, month, degrees)
print(w.round(2), np.hypot(w[1], w[2]).round(2))
print(curve(functions, w, np.array([0, 6, 18])).round(1))
```

```text output
[10.25 -9.51  0.06] 9.51
[ 0.7 19.8 19.8]
```

### Rules

- `np.linalg.solve` and `np.linalg.lstsq` are allowed.
- A function such as `lambda t: 1` returns a single number and stands for a column of ones.
- $N \ge K$, and no function is a mixture of the others at the points in `x`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the table first</summary>

Both functions need the same table, once for the known `x` and once for the new ones. What does one column of it look like? What do you do if a function returns a single number?

</details>

<details>
<summary>Hint 2: from the table to the weights</summary>

How large are $A^\top A$ and $A^\top y$? With the table, everything else is one system of $K$ equations.

</details>

## Theory

### The leftovers stand at a right angle

All possible predictions $A w$ are mixtures of the columns of $A$. They form a plane, or something of a higher dimension, and $y$ lies outside. The closest point in the plane is the one from which the way to $y$ stands at a right angle to the plane, so to every column:

$$A^\top (y - A w) = 0 \quad\Longleftrightarrow\quad A^\top A\, w = A^\top y$$

It is the same reason for which the [closest point on a road](math-vector-projection) is the end of a shadow. The name "normal" comes from there: it is an old word for a right angle.

What does it mean for the errors? No function in the list goes together with them any more. If one did, a little more of it would make the fit better.

### Two waves of one period are one wave

$w_2 \cos t + w_3 \sin t$ is a cosine with the height $\sqrt{w_2^2 + w_3^2}$ that begins later. The time at which it begins is not linear in the formula, so it cannot be fitted this way directly. With two weights for the two waves, it can.

## Explanation

`np.column_stack([np.broadcast_to(f(x), x.shape) for f in functions])` makes the table and turns the constant into a column.

Computing the inverse of $A^\top A$ and multiplying gives the same on paper, with more work and less exact. `np.linalg.lstsq(A, y)` does not form $A^\top A$ at all, and is the better choice when the functions are nearly mixtures of each other, such as $x^{10}$ and $x^{11}$.

The method needs all data at once and a system of $K$ equations, which takes about $K^3$ steps. With a million weights, nobody does it. There one goes down [step by step](math-gradient-descent).

A function with an unknown inside, such as $e^{w x}$, does not fit into the list. Then the best weights have no formula in general.

## Afterwards

<details>
<summary>What is linear in linear regression?</summary>

The weights. The functions that they are multiplied with may be anything, such as waves or powers.

</details>

<details>
<summary>What does the normal equation $A^\top A w = A^\top y$ say about the errors?</summary>

They stand at a right angle to every column of $A$. No column can explain any more of them.

</details>

<details>
<summary>Can you fit $w_1 e^{w_2 x}$ with the normal equation?</summary>

Not directly, since $w_2$ stands in the exponent. With the logarithm of $y$ it becomes a line, which weighs the errors in another way.

</details>
