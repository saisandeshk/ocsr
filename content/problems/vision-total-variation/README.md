---
name: vision-total-variation
title: Less noise, and the edges stay sharp (total variation)
tags: [computer-vision, image-processing, optimization]
difficulty: Intermediate
---

## Statement

To take the noise out of a picture, one can average neighbors, but this blurs the edges as well. There is a better question to ask: which picture is close to the noisy one and has little *up and down* in it? The amount of up and down is the *total variation*, the sum of all differences between neighbors.

Let `x`, $(H, W)$, be a picture, and let $d$ run over all differences between a pixel and the one below it, and between a pixel and the one to its right. Write three functions:

- `total_variation(x)` returns $\sum_d |d|$, a `float`.
- `tv_gradient(x, eps=0.01)` returns the gradient, $(H, W)$, of a version without a corner at 0, $\sum_d \sqrt{d^2 + \varepsilon^2}$.
- `denoise(noisy, weight, steps, lr)` starts with `x = noisy` and does `steps` steps of gradient descent with the step size `lr` on

$$\frac{1}{2} \sum_{i,j} (x_{ij} - \text{noisy}_{ij})^2 + \text{weight} \cdot \sum_d \sqrt{d^2 + \varepsilon^2}$$

### Example

First, a sharp step and a slow ramp, both from 0 to 6. Then a dark and a bright half with noise. One row is shown.

```python
step, ramp = np.array([[0.0, 0, 0, 6, 6, 6, 6]]), np.arange(7.0)[None]
for name, x in (("step", step), ("ramp", ramp)):
    squares = (np.diff(x) ** 2).sum()
    print(f"{name}: total variation {total_variation(x)}, squares {squares}")
clean = np.repeat([[0.0, 5.0]], 8, axis=0).repeat(6, axis=1)
noisy = clean + 0.5 * np.random.default_rng(0).normal(size=clean.shape)
better = denoise(noisy, 0.5, 500, 0.01)
print(noisy[3].round(1))
print(better[3].round(1))
print("mean error:", *(np.abs(x - clean).mean().round(2) for x in (noisy, better)))
```

```text output
step: total variation 6.0, squares 36.0
ramp: total variation 6.0, squares 6.0
[-0.3 -0.1  0.4  0.7 -0.6  0.8  5.7  5.4  5.1  4.8  5.7  6. ]
[0.1 0.1 0.1 0.1 0.1 0.3 5.  5.  5.  5.  5.  5. ]
mean error: 0.4 0.06
```

### Rules

- A picture can have a single row or column.
- At the border there is no difference to anything outside.
- `noisy` stays as it was.

### Hints

<details>
<summary>Hint 1: all differences at once</summary>

`np.diff(x, axis=0)` is every pixel minus the one above it, $(H - 1, W)$.

</details>

<details>
<summary>Hint 2: each difference pulls at two pixels</summary>

The derivative of $\sqrt{d^2 + \varepsilon^2}$ is $\frac{d}{\sqrt{d^2 + \varepsilon^2}}$. For $d = x_b - x_a$, pixel $b$ gets this number and pixel $a$ gets it with a minus.

</details>

## Theory

### Why an edge costs no more than a ramp

Follow one row from left to right. If the values only rise, the differences are all positive, and their sum is the last value minus the first. It does not matter whether the way up is one jump or a hundred small steps. So the total variation has no reason to flatten an edge.

With squares, it is different. A jump of 6 costs 36, and six steps of 1 cost 6. Whoever makes the sum of squares small turns every edge into a ramp, and this is what blurring does.

Noise goes up and down all the time. Each of its small peaks costs twice its height, up and down again, and gains nothing. So noise is what gets removed first.

## Explanation

The weight says how much an up and down may cost. With a small one, the noise stays. With a large one, small details disappear, and at last the picture is one even gray. The result tends to have even areas with sharp borders between them. For drawings and buildings this fits well. In faces, soft shadows turn into steps, like a map with lines of equal height.

The edge has lost a little of its height: both sides move towards each other. This is the price of the first term, a constant pull at the border of every area. It is weaker the larger the area is.

The $\varepsilon$ is needed because $|d|$ has a corner at 0, and there the gradient jumps from $-1$ to 1. Descent on it would shake back and forth forever. With a small $\varepsilon$ the corner is rounded, but the steps must be small: near 0 the curve bends with $1/\varepsilon$. There are better algorithms for this problem that need no $\varepsilon$ at all.

The same term is found wherever a picture is optimized pixel by pixel, for example in [style transfer](vision-content-style-loss). There, it keeps the pixels from flickering.

## Afterwards

<details>
<summary>Why does total variation keep edges, and the sum of squares not?</summary>

A rise costs the same in total variation, no matter how steep it is. With squares, one large jump costs much more than many small steps, so edges are turned into ramps.

</details>

<details>
<summary>What does the result look like if the weight is too large?</summary>

Small details disappear, areas become even, and in the end the whole picture has one value, the mean.

</details>

<details>
<summary>What is the job of epsilon?</summary>

It rounds the corner of the absolute value at 0, so that there is a gradient everywhere and the descent comes to rest.

</details>
