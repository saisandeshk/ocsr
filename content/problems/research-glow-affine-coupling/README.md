---
name: research-glow-affine-coupling
title: Every step can be undone (normalizing flows, Glow)
tags: [generative-models, normalizing-flows, linear-algebra]
difficulty: Advanced
---

## Statement

A *flow* bends a cloud of data points, step by step, until it looks like plain noise. Every step can be undone exactly. So the same model works in both directions: from data to noise to learn, and from noise to data to make something new. And it knows the exact probability density of each point, which GANs and VAEs do not.

One step of Glow has three parts. It works on rows $x$ with an even number $D$ of values:

1. Shift and stretch: $h = (x + \text{bias}) \cdot \text{scale}$.
2. Mix with a square matrix: $h' = W h$.
3. *Coupling*. The first half $h'_a$ stays as it is. A network computes from it how to stretch and shift the second half: $y_b = h'_b \cdot e^{s} + t$, with $(s, t) = \text{net}(h'_a)$.

A step is a dictionary with `"scale"` and `"bias"`, $(D,)$, `"W"`, $(D, D)$, and `"net"`, a function from $(N, D/2)$ to a pair of two arrays $(N, D/2)$. `x` is $(N, D)$, one point in each row.

- `forward(x, step)` returns the pair $(y, \text{logdet})$. `logdet`, $(N,)$, says for each point by how much the step stretches the space around it, as a logarithm: the sum of all $\ln |\text{scale}|$, plus $\ln |\det W|$, plus the sum of $s$.
- `inverse(y, step)` returns the `x` that was there before.
- `log_density(x, steps)` returns $\ln p(x)$, $(N,)$, for a model with several steps, one after the other. With $z$ as the result of the last step:

$$\ln p(x) = -\frac{1}{2} \sum_d z_d^2 - \frac{D}{2} \ln 2\pi + \sum_\text{steps} \text{logdet}$$

`random_step(D, seed)` is there for you.

### Example

Eight points go through three steps and come back. Then the density is added up over a fine grid. If the determinants are right, the sum is 1.

```python
steps = [random_step(2, seed) for seed in range(3)]
x = np.random.default_rng(0).normal(size=(8, 2))
y = x
for step in steps:
    y, _ = forward(y, step)
back = y
for step in reversed(steps):
    back = inverse(back, step)
print(f"moved by up to {np.abs(y - x).max():.1f}")
print("back again:", np.allclose(back, x, atol=1e-12))
line = np.arange(-15, 15, 0.05)
grid = np.stack(np.meshgrid(line, line), axis=-1).reshape(-1, 2)
print(round(np.exp(log_density(grid, steps)).sum() * 0.05**2, 4))
```

```text output
moved by up to 2.8
back again: True
1.0
```

### Rules

- No `scale` is 0, and `W` can be inverted. Scales can be negative, and so can the determinant.
- `net` cannot be undone, and nobody has to.
- An empty list of steps gives the density of plain noise.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: rows instead of columns</summary>

$h' = W h$ is written for a column. For points in rows, it is `h @ W.T`.

</details>

<details>
<summary>Hint 2: undoing the coupling</summary>

After the coupling, the first half is still there, unchanged. What can you compute from it that you need for the second half?

</details>

<details>
<summary>Hint 3: the logarithm of a determinant</summary>

`np.linalg.slogdet(W)` returns the sign and the logarithm of the absolute value. `np.log(np.linalg.det(W))` fails for negative ones, and for large matrices the determinant is 0 or infinite as a float.

</details>

## Theory

### Why the density needs a determinant

Push a cloud of points through a function that stretches a region to twice its area. The same points now fill twice the room, so the density there is half as large. For a small region around $x$, the factor is $|\det J|$, with $J$ as the matrix of all derivatives of $z$ with respect to $x$. So $p(x) = p(z) \cdot |\det J|$, and for several steps the factors are multiplied, or their logarithms added.

### Why coupling is so cheap

A determinant of a $D \times D$ matrix costs about $D^3$ operations, and that for each point. The coupling is built so that nobody has to compute one. Its matrix of derivatives is

$$J = \begin{pmatrix} I & 0 \\ \ast & \text{diag}(e^s) \end{pmatrix}$$

The part $\ast$ holds the derivatives of the network and may be as wild as it likes. For a triangular matrix, the determinant is the product of the diagonal, $e^{\sum s}$. So the network can be deep, need not be invertible, and its derivatives never appear.

## Explanation

Each part covers for the weakness of another. The coupling changes only the second half, so the values must be mixed before the next step, or the first half would stay raw data to the end. This is what $W$ does. Older flows swapped the halves instead. The shift and stretch at the start take the place of a batch normalization, which would make points depend on each other. Its numbers are set once, so that the first batch has mean 0 and variance 1, and then learned.

In Glow, the points are pictures, and the $D$ values are the channels of one place. Each of the $H \cdot W$ places gets the same scale and the same matrix, a [convolution of 1 by 1](vision-modern-pointwise-conv). So their logarithms count $H \cdot W$ times.

What does all this cost? Every step must keep all $D$ numbers, since nothing may get lost. A flow cannot summarize a picture in a short code, and needs many steps for what others do with few. Today flows are used where the exact density counts, in physics for example, and the idea lives on in [flow matching](vision-flow-matching).

## Afterwards

<details>
<summary>How can a coupling step be undone, although the network in it cannot?</summary>

The first half passes unchanged. So the same input is there on the way back, the network gives the same stretch and shift, and these are undone for the second half.

</details>

<details>
<summary>Why does the density of a flow contain the logarithm of a determinant?</summary>

It says by how much each step stretches the space around a point. Where the space is stretched, the same points are spread over more room, and the density is lower.

</details>

<details>
<summary>What would be missing if a flow consisted of coupling steps alone?</summary>

The first half would never change. Between two couplings, the values have to be mixed or swapped.

</details>
