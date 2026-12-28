---
name: problem-54-elastic-net-penalty
title: Two equal columns should share the work
tags: [regression, regularization, optimization]
difficulty: Intermediate
---

## Statement

The [lasso](problem-53-lasso-soft-threshold) has a weakness. If two columns say the same, such as the size of a house in square meters and in square feet, it does not care which of them gets the weight, and the result hangs on chance. A second penalty with squares settles this, because $1^2 + 1^2$ is less than $2^2 + 0^2$. Both together are the elastic net:

$$L(w) = \frac{1}{2N} \lVert y - Xw \rVert^2 + \lambda_1 \sum_j |w_j| + \frac{\lambda_2}{2} \sum_j w_j^2$$

You minimize it with a method that works for any smooth loss with such a penalty. Each round has two halves. First a gradient step with the learning rate $\eta$, for the first term alone. Then the penalties, all at once, by a formula:

$$z = w - \eta \cdot \tfrac{1}{N} X^\top (Xw - y) \qquad\qquad w_j \leftarrow \frac{S(z_j,\; \eta \lambda_1)}{1 + \eta \lambda_2}$$

- `shrink(z, lr, l1, l2)` does the second half, for an array of any shape.
- `elastic_net(X, y, l1, l2, start, steps)` makes `steps` rounds from the weights `start`, `(d,)`, and returns the last weights. The learning rate is $\eta = N / s^2$, where $s$ is the largest singular value of `X`.

`soft_threshold(z, t)`, the $S$ above, is there for you.

### Example

Columns 0 and 1 are the same. Both runs start with all the weight on column 0. Without the squares, it stays there. With them, both columns end up with the same weight. Column 2 is not needed and gets 0 in both cases.

```python
rng = np.random.default_rng(1)
a, b = rng.normal(size=(2, 200))
X = np.column_stack([a, a, b])
start = np.array([2.0, 0.0, 0.0])
for l2 in (0.0, 0.1):
    print(l2, elastic_net(X, 2 * a, 0.1, l2, start, 2000).round(3))
```

```text output
0.0 [1.884 0.    0.   ]
0.1 [0.89 0.89 0.  ]
```

### Rules

- `start`, `X` and `y` stay as they are. With `steps = 0`, the result has the numbers of `start`.
- `X` is not all zeros.

### Hints

<details>
<summary>Hint 1: which part goes where</summary>

The gradient step knows nothing about the penalties. If you also put $\lambda_2 w$ into the gradient, it counts twice.

</details>

<details>
<summary>Hint 2: the largest singular value</summary>

`np.linalg.norm(X, 2)` returns it for a matrix. Without the 2, you get another norm.

</details>

## Theory

### Where the second half comes from

A gradient step has a second meaning. $z$ is the lowest point of a parabola that replaces the smooth part: $\frac{1}{2\eta} \lVert w - z \rVert^2$. So instead of ignoring the penalties, one adds them to this parabola and looks for the lowest point of both together. The columns no longer mix there, and each weight has a small problem of its own:

$$\min_{w} \; \frac{1}{2\eta}(w - z)^2 + \lambda_1 |w| + \frac{\lambda_2}{2} w^2$$

For $w > 0$ the slope is 0 where $\frac{1}{\eta}(w - z) + \lambda_1 + \lambda_2 w = 0$, so $w = \frac{z - \eta\lambda_1}{1 + \eta\lambda_2}$. The other side is the same with the sign turned around, and in between the lowest point is 0.

If $\frac{1}{\eta}$ is at least the largest curvature of the smooth part, which is $s^2 / N$, the parabola lies above it everywhere. Then no round makes the loss larger.

## Explanation

A plain gradient step on all three terms would never give exact zeros. The slope of $|w|$ jumps from $-\lambda_1$ to $\lambda_1$, and the weights would hop back and forth around 0. The second half handles the corner by a formula and lands on 0.

The squares also help the search. In the direction in which one of the equal columns gains what the other loses, the first two terms are flat, and there is nothing to choose by. $\frac{\lambda_2}{2} \sum w_j^2$ is curved in every direction, so there is exactly one best $w$, from every start.

Compared with the lasso in the previous problem, which goes column by column, this method needs only products with `X` and its transpose. It runs well on a GPU, and in place of the squared error one can put the loss of a neural network. It is known as proximal gradient descent, or ISTA. AdamW does something related with its weight decay: the penalty is applied as a step of its own and stays out of the gradient.

In scikit-learn, `ElasticNet(alpha, l1_ratio)` has $\lambda_1 = $ `alpha * l1_ratio` and $\lambda_2 = $ `alpha * (1 - l1_ratio)`.

## Afterwards

<details>
<summary>What does the lasso do with two equal columns, and what does the elastic net do?</summary>

For the lasso, every split of the weight between them is equally good. The elastic net gives both the same weight, because the squares are smallest then.

</details>

<details>
<summary>How does one minimize a smooth loss plus a penalty with corners?</summary>

In turns: a gradient step on the smooth part alone, then a formula that moves each weight toward 0 and sets the small ones to 0.

</details>
