---
name: linear-regression-huber-loss
title: Squared when small, absolute when large (Huber loss)
tags: [machine-learning, linear-regression, loss, outliers]
difficulty: Intermediate
---

## Statement

The squared error lets a single wrong row bend the whole line. The [absolute error](linear-regression-l1-loss-mae) does not, but it has a corner at 0, and a method that follows the slope never comes to rest there. The *Huber loss* takes the best of both. With the miss $r = \hat{y} - y$ and a limit $\delta > 0$, a row costs

$$h(r) = \begin{cases} \frac{1}{2} r^2 & \lvert r \rvert \le \delta \\ \delta \left( \lvert r \rvert - \frac{1}{2} \delta \right) & \lvert r \rvert > \delta \end{cases}$$

How does one find the best line for it? By asking each row how much it is to be trusted. A row with a miss of up to $\delta$ gets the weight 1, and one farther away gets less:

$$v(r) = \min\left(1,\; \frac{\delta}{\lvert r \rvert}\right)$$

Then one solves the ordinary squared problem with these weights, looks at the new misses, and does it again.

- `huber_loss(input, target, delta=1.0)` returns the mean of $h$ over all numbers, as a `float`.
- `row_weights(r, delta)` returns $v$ for each miss, $(N,)$.
- `huber_fit(X, y, delta, steps)` returns the weights $w$ of the linear model $Xw$, $(D,)$. Begin with the $w$ that makes the plain sum of squares smallest. Then, `steps` times, compute the row weights from the current misses, and take the $w$ with the smallest $\sum_n v_n\, (x_n \cdot w - y_n)^2$.

`X` is $(N, D)$ and `y` is $(N,)$. For a line with an intercept, `X` has a column of ones.

### Example

Points near $y = 2x + 1$ with one wrong row at the end. After a few rounds, this row has hardly any say.

```python
x = np.arange(8.0)
y = np.array([1.1, 2.8, 5.0, 7.2, 8.9, 11.1, 12.9, 150.0])
X = np.column_stack([x, np.ones(8)])
for steps in (0, 1, 3, 30):
    w = huber_fit(X, y, delta=0.5, steps=steps)
    print(steps, w.round(2), row_weights(X @ w - y, 0.5).round(3)[-3:])
print(huber_loss(np.array([0.5, 3.0]), np.zeros(2)))
```

```text output
0 [ 13.25 -21.49] [0.015 0.011 0.006]
1 [  7.8  -10.47] [0.029 0.021 0.005]
3 [ 3.06 -1.02] [0.158 0.113 0.004]
30 [2.07 0.87] [1.    1.    0.004]
1.3125
```

### Rules

- A miss of 0 has the weight 1, and there are no warnings from NumPy.
- The columns of `X` are independent of each other, and $N \ge D$.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a weight without a division by 0</summary>

$\delta / \lvert r \rvert$ is only needed where $\lvert r \rvert > \delta$. What does $\delta / \max(\lvert r \rvert, \delta)$ give in both cases?

</details>

<details>
<summary>Hint 2: weights inside the squares</summary>

$v\,(x \cdot w - y)^2$ is the same as $\left(\sqrt{v}\, x \cdot w - \sqrt{v}\, y\right)^2$. So multiply each row of `X` and each number of `y` by $\sqrt{v}$, and call `np.linalg.lstsq` as usual.

</details>

## Theory

### Why weighted squares lead to the best line

At the best $w$, the slope of the total loss is 0. The slope of $h$ is $r$ between $-\delta$ and $\delta$, and $\pm\delta$ outside. This can be written as one expression, $v(r) \cdot r$, with the weight from above. So the condition is

$$\sum_n v(r_n)\, r_n\, x_n = 0$$

If the $v_n$ were fixed numbers, this would be the condition for the smallest $\sum_n v_n r_n^2$, and that problem has a solution in closed form. They are not fixed, since they depend on $w$. So one guesses them, solves, and guesses better. When nothing changes any more, the condition holds, and since the Huber loss has a single valley, this is the best line.

### Why it cannot run away

For fixed weights, $\frac{1}{2} v r^2$ plus a constant is a parabola that touches $h$ at the current miss and lies above it everywhere else. Going to the lowest point of the parabolas can therefore never raise the true loss.

## Explanation

A miss of 150 pulls with the force $\delta$, and so does one of 1500. In the end the wrong row has the weight 0.004, and that is not a decision that somebody made. It follows from the loss.

$\delta$ is the border between noise and mistake, in the units of $y$. A common choice is 1.35 times the spread of the good rows: if there are no wrong rows at all, one then loses only 5 % of the precision. `HuberRegressor` in scikit-learn estimates this spread along with the line. With a very large $\delta$ the result is the ordinary line, with a very small one that of the absolute error.

In deep learning the same function is called *smooth L1*, for example for the [corners of boxes](vision-box-encode-decode) in object detection. There, $h$ is divided by $\delta$, so that the slope far outside is 1. For $\delta = 1$ the two agree. In reinforcement learning, clipping the error of a value to the range from $-1$ to $1$ is the same as taking the Huber loss: its slope is the clipped miss.

## Afterwards

<details>
<summary>What does the slope of the Huber loss look like?</summary>

It is the miss itself, clipped to the range from $-\delta$ to $\delta$.

</details>

<details>
<summary>How do you minimize a loss like this if you can only solve squared problems?</summary>

Give each row a weight that turns the slope of the square into that of the loss, solve, compute the weights anew, and repeat.

</details>

<details>
<summary>What happens for a very large and for a very small delta?</summary>

For a very large one it is the squared error, for a very small one the absolute error.

</details>
