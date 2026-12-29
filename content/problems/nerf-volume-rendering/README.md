---
name: nerf-volume-rendering
title: A picture of fog (volume rendering)
tags: [computer vision, rendering, nerf]
difficulty: Intermediate
---

## Statement

A neural radiance field (NeRF) learns a scene from photos. It has no surfaces and no triangles. For every place in space it says two things: a color, and a *density* $\sigma$, which is how strongly the place stops light. Air has the density 0, fog a small one, a wall a very large one.

To get a picture, one sends [a ray through each pixel](mvg-pinhole-camera) and adds up what is met on the way. The ray is cut into $S$ pieces, from the edge $t_i$ to the edge $t_{i+1}$. Inside a piece, density and color do not change. The part of the final color that comes from piece $i$ is its *weight*:

$$w_i = T_i\,\bigl(1 - e^{-\sigma_i (t_{i+1} - t_i)}\bigr), \qquad T_i = \exp\Bigl(-\sum_{j < i} \sigma_j (t_{j+1} - t_j)\Bigr)$$

The bracket is the part of the light that the piece stops. $T_i$ is the part that all the pieces before it have let through.

Write two functions, for $R$ rays at once.

- `weights(density, edges)`: `density` is `(R, S)`, `edges` is `(R, S + 1)`. Return $w$, `(R, S)`.
- `render(density, color, edges, background)`: `color` is `(R, S, 3)`, and `background` is one color, `(3,)`. Return two arrays:
  - the color of each ray, `(R, 3)`: the sum of $w_i$ times the color of piece $i$, plus the background times the part of the light that nothing has stopped,
  - the depth of each ray, `(R,)`: the mean of the middles of the pieces, $\sum_i w_i m_i / \sum_i w_i$ with $m_i = (t_i + t_{i+1})/2$.

### Example

White fog between 1 and 2, then nothing, and then a red wall between 5 and 6. The background is black.

```python
edges = np.array([[0.0, 1, 2, 5, 6]])
density = np.array([[0, 0.7, 0, 100]])
color = np.array([[[0.0, 0, 0], [1, 1, 1], [0, 0, 0], [1, 0, 0]]])
print(weights(density, edges).round(3))
pixel, depth = render(density, color, edges, np.zeros(3))
print(pixel.round(3), depth.round(2))
```

```text output
[[0.    0.503 0.    0.497]]
[[1.    0.503 0.503]] [3.49]
```

The pixel is pink, as it should be. But look at the depth: the mean of fog and wall is a place where there is nothing at all.

### Rules

- The edges rise along each ray. The pieces may have different lengths, and each ray has edges of its own.
- Densities are 0 or larger, and may be so large that a piece stops everything.
- A ray on which nothing stops any light has the color of the background, and its depth is `nan`.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: a sum that leaves out the piece itself</summary>

`np.cumsum` includes the piece at which it stands. $T_i$ needs the sum of the pieces *before* $i$. What is $T_0$, and how do the other ones follow from the running sum?

</details>

<details>
<summary>Hint 2: a shorter formula</summary>

Write $w_i$ without the bracket: $T_i - T_i e^{-\sigma_i(t_{i+1}-t_i)}$. What is the second part?

</details>

<details>
<summary>Hint 3: the light that is left</summary>

All weights of a ray and the light that nobody stopped make 1 together.

</details>

## Theory

### Where the exponential comes from

Take a thin slice of the thickness $\mathrm dt$. It stops the part $\sigma\,\mathrm dt$ of the light that arrives. So the light $T$ that is left changes by

$$\mathrm dT = -\sigma\,T\,\mathrm dt \quad\Rightarrow\quad T(t) = e^{-\sigma t}$$

for a constant $\sigma$. Two pieces behind each other let through the product of what each lets through, and the exponents add up. That gives the sum in $T_i$.

This is why the bracket is not $\sigma_i (t_{i+1} - t_i)$. For thin pieces both are nearly equal. But with the exponential, a piece that is cut into two halves stops exactly as much as before. The picture does not depend on where one happens to cut.

### The weights are probabilities

$w_i$ is the light that arrives at piece $i$ minus the light that leaves it:

$$w_i = T_i - T_{i+1}$$

In the sum over all pieces, everything cancels but the first and the last term, so $\sum_i w_i = 1 - T_S$. It never exceeds 1. One can read $w_i$ as the probability that a particle of light, sent along the ray, ends in piece $i$.

## Explanation

The solution uses the second form: the light before each piece minus the light behind it. No quotient, no loop, and nothing that could leave the range from 0 to 1.

Every step is differentiable, and that is the point of the method. The color of the pixel depends smoothly on each density. So the difference between the picture and a photo has a gradient that says where in space there should be more, and where less. With triangles, a small change moves an edge over a pixel or it does not, and no gradient says so.

The first NeRF program gives the last piece a length of $10^{10}$. Whatever density stands there then stops all light that is left. With edges and a background of its own, as here, nothing special is needed.

The depth of the example is not a mistake in the program. A mean of two places does not have to be one of them. Whoever builds a 3D model from such depths gets points that float in the air around every edge. Many programs take the median instead: the first place at which half of the light has been stopped.

## Afterwards

<details>
<summary>Why does a piece of a ray stop 1 − exp(−σδ) of the light, and not σδ?</summary>

Every thin slice stops a part of what the slices before it have left, and that gives an exponential. It never stops more than everything, and cutting a piece in two changes nothing.

</details>

<details>
<summary>What do the weights of a ray add up to?</summary>

To the part of the light that was stopped, at most 1. The rest shows the background.

</details>

<details>
<summary>Why can the depth of a NeRF be a place where nothing is?</summary>

It is a weighted mean along the ray. If one half of the light ends in front and the other half far behind, the mean lies between them, in the empty space.

</details>
