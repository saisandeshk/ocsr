---
name: math-hessian
title: Curvature without the matrix of a trillion numbers
tags: [math, calculus, hessian, optimization]
difficulty: Advanced
---

## Statement

The gradient says how steep a loss is. How fast this steepness changes stands in the *Hessian*, the matrix of all second derivatives,

$$H_{ij} = \frac{\partial^2 f}{\partial x_i\, \partial x_j}$$

For a network with a million weights, it has a trillion entries. Nobody builds it. Most of the time one does not need the matrix but only its product with one vector $v$: how does the gradient change if I move along $v$? This can be measured directly:

$$H v \approx \frac{\nabla f(x + \varepsilon v) - \nabla f(x - \varepsilon v)}{2\, \varepsilon}$$

Two gradients are enough, whatever the number of weights.

Write two functions. `grad` is a function that takes a point $(N,)$ and returns the gradient of a loss there, $(N,)$. `x` and `v` are $(N,)$.

`hessian_times(grad, x, v, eps=1e-5)` returns $Hv$, $(N,)$.

`hessian(grad, x, eps=1e-5)` returns all of $H$, $(N, N)$, for a small $N$, by calling the first function.

### Example

The function $x_1^2 x_2 + 3 x_2^2$ has the second derivatives $2x_2$, $2x_1$ and $6$. Moving along both axes at once changes the slopes by 6 and 8.

```python
def grad(x):
    return np.array([2 * x[0] * x[1], x[0] ** 2 + 6 * x[1]])

x = np.array([1.0, 2.0])
print(hessian_times(grad, x, np.array([1.0, 1.0])).round(4))
print(hessian(grad, x).round(4))
```

```text output
[6. 8.]
[[4. 2.]
 [2. 6.]]
```

### Rules

- `hessian_times` calls `grad` exactly twice, and builds no matrix.
- $H$ is symmetric, but rounding makes the entries $ij$ and $ji$ differ a little. Return the mean of both, so that `H[i, j] == H[j, i]` holds exactly.
- The tests allow an error of `1e-5`. All vectors `v` have a length around 1.
- `x` and `v` may hold whole numbers, and are not changed.

### Hints

<details>
<summary>Hint 1: the whole matrix from products</summary>

What do you get if you multiply a matrix with the vector $(0, 1, 0, \dots, 0)$?

</details>

<details>
<summary>Hint 2: exactly symmetric</summary>

You have a matrix that is nearly symmetric. Which matrix holds the entry $ji$ in the place $ij$?

</details>

## Theory

### Why the difference of two gradients is Hv

Take entry $i$ of the gradient, $g_i(x) = \partial f / \partial x_i$. It is a function of several inputs like any other. A small step $\varepsilon v$ [changes it](math-partial-derivatives) by

$$g_i(x + \varepsilon v) - g_i(x) \approx \varepsilon \sum_j \frac{\partial g_i}{\partial x_j}\, v_j = \varepsilon \sum_j H_{ij} v_j$$

So the change is $\varepsilon H v$. Steps to both sides cancel the largest part of the error.

### How far should the next step go?

With $g$ as the gradient at $x$, the loss after a step of the length $t$ downhill is about

$$f(x - t g) \approx f(x) - t\; g \cdot g + \tfrac{1}{2}\, t^2\; g \cdot H g$$

If $g \cdot Hg$ is positive, this is lowest for $t = \dfrac{g \cdot g}{g \cdot H g}$. One product with the Hessian gives the best learning rate for this step.

## Explanation

The order of differentiation does not matter for smooth functions: the slope along $j$ of the slope along $i$ is the slope along $i$ of the slope along $j$. That is why $H$ is symmetric. Averaging removes the rounding errors that break this, and `np.linalg.eigh` can be used on the result to see whether the point is [a valley, a peak or a saddle](math-definiteness-classification).

With [power iteration](problem-9-power-iteration) one finds the largest curvature of a real network from such products alone. If the learning rate is larger than 2 divided by it, plain gradient descent bounces up the walls of the valley.

Frameworks compute $Hv$ exactly, by differentiating $\nabla f \cdot v$ once more. It costs about as much as two gradients too.

With only values of $f$ and no gradient, one needs second differences. They divide by $\varepsilon^2$, so rounding hurts far more, and $\varepsilon$ has to be larger, about `1e-4`.

## Afterwards

<details>
<summary>How do you multiply a vector with the Hessian without building it?</summary>

Take the gradient a small step along the vector and a small step back, and divide the difference by the distance.

</details>

<details>
<summary>Why is the Hessian symmetric?</summary>

For smooth functions, it does not matter along which of two inputs one differentiates first.

</details>

<details>
<summary>How large is the Hessian of a network with a million weights?</summary>

A million times a million, a trillion entries. In single precision that is 4 terabytes.

</details>
