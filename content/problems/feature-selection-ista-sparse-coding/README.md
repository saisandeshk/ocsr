---
name: feature-selection-ista-sparse-coding
title: Four stars behind a blurred picture (sparse coding, ISTA)
tags: [sparse, optimization, signal-processing]
difficulty: Advanced
---

## Statement

A telescope blurs: each star becomes a spot, and neighboring spots run into each other. You know how it blurs, $y = Dx$, and want $x$ back. Solving the equations is of no use. The tiniest noise in $y$ gives stars of the brightness 160,000 and $-160,000$ side by side. What helps is to know that there are *few* stars. So one looks for the $x$ with the smallest

$$F(x) = \frac{1}{2} \lVert y - Dx \rVert^2 + \lambda \sum_j \lvert x_j \rvert$$

The second term makes most entries exactly 0. *ISTA* finds this $x$ by turns: a step of gradient descent for the first term, and then every entry is moved toward 0 by a fixed amount, as in the [lasso](problem-53-lasso-soft-threshold):

$$x \leftarrow S\Big(x - \tfrac{1}{L} D^\top (Dx - y),\; \tfrac{\lambda}{L}\Big)$$

$S$ is `soft_threshold(z, t)`, which the starter brings along, and $L$ is the largest eigenvalue of $D^\top D$.

*FISTA* is a small change with a large effect. The step does not start from $x$, but from a point $z$ a little beyond it, in the direction of the last move. With $z = x = 0$ and $s = 1$ at the start, each round does

$$x_{\text{new}} = S\Big(z - \tfrac{1}{L} D^\top (Dz - y),\; \tfrac{\lambda}{L}\Big), \quad s_{\text{new}} = \frac{1 + \sqrt{1 + 4s^2}}{2}, \quad z = x_{\text{new}} + \frac{s - 1}{s_{\text{new}}} (x_{\text{new}} - x)$$

- `objective(D, y, x, lam)` returns $F(x)$ as a `float`.
- `ista(D, y, lam, steps)` and `fista(D, y, lam, steps)` start at 0 and return $x$, $(d,)$, after so many rounds. `D` is $(n, d)$ and `y` is $(n,)$.

### Example

Four stars, at 20, 27, 60 and 75, one of them with a negative brightness. FISTA after 1,000 rounds is where ISTA is after 10,000.

```python
t = np.arange(100)
D = np.exp(-((t[:, None] - t) ** 2) / 8)
x = np.zeros(100)
x[[20, 27, 60, 75]] = [2, 1, -1.5, 1]
y = D @ x + 0.02 * np.random.default_rng(0).normal(size=100)
print((np.linalg.solve(D, y)[18:23] / 1000).round(), "thousand")
for steps in (100, 1000, 10_000):
    values = [way(D, y, 0.1, steps) for way in (ista, fista)]
    print(steps, [round(objective(D, y, v, 0.1), 4) for v in values])
found = fista(D, y, 0.1, 10_000)
places = np.flatnonzero(np.abs(found) > 0.1)
print(places, found[places].round(2))
```

```text output
[-159.  162. -164.  165. -165.] thousand
100 [0.623, 0.5681]
1000 [0.577, 0.5637]
10000 [0.5637, 0.5637]
[20 27 60 75] [ 1.98  0.94 -1.48  0.97]
```

### Rules

- $L$ is above 0. With 0 steps, the result is zero.
- Compute $L$ once, and not in each round.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the largest eigenvalue</summary>

`np.linalg.norm(D, 2)` is the largest singular value of $D$. How is it related to the largest eigenvalue of $D^\top D$?

</details>

<details>
<summary>Hint 2: what FISTA must remember</summary>

Three things from round to round: $x$, $z$ and $s$. The new $z$ needs the old $x$ *and* the old $s$. In which order do you overwrite them?

</details>

## Theory

### Why a step of 1/L is safe

The slope of the first term changes by at most $L$ per unit of distance. So around the current point $z$, a parabola with the curvature $L$ lies above it everywhere:

$$\frac{1}{2} \lVert y - Dx \rVert^2 \;\le\; \text{const} + \frac{L}{2} \Big\lVert x - \big(z - \tfrac{1}{L} \text{gradient}\big) \Big\rVert^2$$

Add $\lambda \sum \lvert x_j \rvert$ to the right side. Now each entry stands for itself, and its lowest point is the soft threshold of $z - \frac{1}{L} \text{gradient}$ with $\frac{\lambda}{L}$. So one round of ISTA goes to the lowest point of a bowl that touches $F$ from above. $F$ can never rise.

### Why the detour is faster

In a long narrow valley, gradient descent takes many small steps in nearly the same direction. FISTA notices that it keeps going the same way, and reaches farther each time: $\frac{s-1}{s_{\text{new}}}$ grows from 0 toward 1. After $k$ rounds, the distance of $F$ from its smallest value falls like $1/k^2$ and no longer like $1/k$. No method that uses only gradients can do better than that in general. The price is that $F$ may rise now and then.

## Explanation

The brightness of the found stars is a little too small: 1.98 for 2 and 0.94 for 1. The penalty pulls each entry toward 0. If one wants to know the values, one fits them anew by least squares with only the places found, which is what [matching pursuit](feature-selection-orthogonal-matching-pursuit) does anyway.

The first line of the output shows what a direct solution does. $D$ has an inverse, and the equations are solved correctly. But a blur nearly wipes out fine details, and undoing it means multiplying them, noise included, by a huge number.

[Going through the entries one by one](problem-53-lasso-soft-threshold) is usually faster for tables that fit into memory, and it is what `Lasso` in scikit-learn does. ISTA needs only products with $D$ and $D^\top$. For a blur these can be computed without the matrix, by a [convolution](conv1d-valid-company-237), and for a picture with a million points that is the only way.

Sparse coding goes further and learns the atoms, the columns of $D$, too. On small pieces of photographs, they become short lines and edges, much like in the first layer of a network for pictures.

## Afterwards

<details>
<summary>What does one round of ISTA consist of?</summary>

A step of gradient descent for the squared error, and then each entry is moved toward 0 by a fixed amount. What is closer to 0 becomes exactly 0.

</details>

<details>
<summary>Why does solving the equations not help to undo a blur?</summary>

The blur nearly wipes out fine details. Undoing it multiplies them by huge numbers, and the noise along with them.

</details>

<details>
<summary>What does FISTA change, and what does one gain?</summary>

It starts each step from a point a little beyond the last one, in the direction of the last move. The error falls like $1/k^2$ and not like $1/k$.

</details>
