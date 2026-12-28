---
name: math-gradient-descent
title: Too careful, or too bold?
tags: [math, optimization, gradient-descent]
difficulty: Intermediate
---

## Statement

Gradient descent takes a step against the slope, again and again:

$$x \leftarrow x - \eta\, \nabla f(x)$$

If the *learning rate* $\eta$ is too small, it crawls. If it is too large, each step lands higher up on the other side, and the numbers explode. Where is the limit? For a valley with the matrix $H$ of second derivatives, there is an exact answer. The limit depends on the *steepest* direction alone, and the speed on the flattest one.

Let $\lambda_{\min}$ and $\lambda_{\max}$ be the smallest and the largest eigenvalue of $H$. Then

$$\eta_{\text{limit}} = \frac{2}{\lambda_{\max}}, \qquad \eta_{\text{best}} = \frac{2}{\lambda_{\min} + \lambda_{\max}}$$

Write two functions.

`descend(grad, x, rate, steps)` returns the whole path, $(\text{steps} + 1, N)$: the start `x`, $(N,)$, and the point after each step. `grad` takes a point $(N,)$ and returns the gradient there.

`rates(H)` returns the pair of $\eta_{\text{limit}}$ and $\eta_{\text{best}}$, both `float`, for a symmetric $H$, $(N, N)$, with positive eigenvalues.

### Example

A valley ten times as steep in one direction as in the other. After 30 steps, the small rate is still halfway in the flat direction, the best one is nearly there in both, and one just above the limit is thrown out of the steep one.

```python
H = np.array([[1.0, 0.0], [0.0, 10.0]])
limit, best = rates(H)
print(round(limit, 3), round(best, 3))
for rate in (0.02, best, 0.21):
    path = descend(lambda x: H @ x, np.array([10.0, 1.0]), rate, 30)
    print(round(rate, 3), path[-1].round(3).tolist())
```

```text output
0.2 0.182
0.02 [5.455, 0.001]
0.182 [0.024, 0.002]
0.21 [0.008, 17.449]
```

### Rules

- With 0 steps, the path has one row, the start.
- `np.linalg.eigvalsh` is allowed.
- `x` may hold whole numbers, and is not changed.

### Hints

<details>
<summary>Hint 1: keeping the path</summary>

If you change one array in place and store it each time, what does the list hold in the end?

</details>

## Theory

### Every direction shrinks on its own

Near the lowest point $x^*$, the gradient is $H (x - x^*)$. So the distance $e = x - x^*$ becomes $(I - \eta H)\, e$ in each step. Along an eigenvector with the eigenvalue $\lambda$, that is a multiplication with

$$1 - \eta \lambda$$

The distance shrinks if this number lies between $-1$ and 1. For $\lambda > 0$, this means $\eta < 2 / \lambda$, and the largest $\lambda$ sets the strictest limit. If $1 - \eta\lambda$ is negative, the path jumps from side to side.

### Why the best rate balances both ends

The slowest direction is the one with the largest $|1 - \eta \lambda|$. For a small $\eta$ it is the flattest one, for a large $\eta$ the steepest one. The best $\eta$ makes both equal: $1 - \eta \lambda_{\min} = \eta \lambda_{\max} - 1$. Solved for $\eta$, it is the formula above. With $\kappa = \lambda_{\max} / \lambda_{\min}$, each step then leaves the share

$$\frac{\kappa - 1}{\kappa + 1}$$

of the distance. For $\kappa = 10$ that is 82%. For $\kappa = 1000$ it is 99.8%, and it takes about 350 steps to halve the distance.

## Explanation

The number of weights does not occur in all this. What makes a problem hard is $\kappa$, the ratio between steep and flat. That is why one [scales features](math-feature-scaling) and normalizes layers: it makes the valley rounder.

Momentum helps with the same trouble. In the flat direction the steps add up, in the steep one they cancel. Then about $\sqrt{\kappa}$ counts instead of $\kappa$. Methods like [Adam](dl-training-adam-full-update) give each weight a rate of its own.

For a real network, $H$ changes along the way, and nobody computes its eigenvalues. One tries rates, and takes one somewhat below the point where the loss explodes. It has been observed that during training the largest curvature grows until it is about $2 / \eta$, so the path ends up near its own limit.

## Afterwards

<details>
<summary>What is the largest learning rate for which gradient descent in a valley still converges?</summary>

Just below $2 / \lambda_{\max}$, with the largest eigenvalue of the matrix of second derivatives.

</details>

<details>
<summary>Why is a long narrow valley slow for gradient descent?</summary>

The steep direction limits the rate, and with that rate the flat direction hardly moves.

</details>

<details>
<summary>The loss jumps up and down and grows. What do you change first?</summary>

The learning rate. Make it smaller.

</details>
