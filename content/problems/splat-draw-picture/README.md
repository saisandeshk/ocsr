---
name: splat-draw-picture
title: A picture out of thousands of soft spots (Gaussian splatting)
tags: [computer vision, rendering, gaussian splatting]
difficulty: Mastery
---

## Statement

A scene of [soft spots in space](splat-project-gaussian) has become a list of ellipses in the picture. Now they are laid over each other. A spot stops a part of the light that comes from behind it, most of it at its middle $\mu_i$ and less toward its edge. At a pixel $p$ it stops

$$a_i(p) = o_i\,\exp\Bigl(-\tfrac12\, d^2\Bigr), \qquad d^2 = (p - \mu_i)^\top\, \Sigma_i^{-1}\, (p - \mu_i)$$

where $o_i$ is the *opacity* of the spot. Beyond three sizes, where $d^2 > 9$, it stops nothing.

Go through the spots from the nearest to the farthest. As with [fog along a ray](nerf-volume-rendering), each one adds its color $c_i$, times what it stops of the light that is left. What is left at the end shows the background $c_{bg}$:

$$C(p) = \sum_i c_i\,a_i(p)\prod_{j \text{ before } i}\bigl(1 - a_j(p)\bigr) \;+\; c_{bg}\prod_{j}\bigl(1 - a_j(p)\bigr)$$

Write `draw(means, covs, colors, opacity, depth, shape, background)`. For $N$ spots, `means` is `(N, 2)` and `covs` is `(N, 2, 2)`, both in pixels, `colors` is `(N, 3)`, and `opacity` and `depth` are `(N,)`. `shape` is the pair $(H, W)$, and `background` is `(3,)`. Return the picture, `(H, W, 3)`.

### Example

A red spot and a blue one at the same place, in a picture of one row, before a black background. Then the same with the two depths swapped.

```python
means = np.array([[3.0, 0], [3.0, 0]])
covs = np.array([np.eye(2), 4 * np.eye(2)])
colors = np.array([[1.0, 0, 0], [0, 0, 1]])
opacity = np.array([0.9, 0.9])
for depth in np.array([[1.0, 2.0], [2.0, 1.0]]):
    row = draw(means, covs, colors, opacity, depth, (1, 7), np.zeros(3))[0]
    print("red ", row[:, 0].round(2))
    print("blue", row[:, 2].round(2))
```

```text output
red  [0.01 0.12 0.55 0.9  0.55 0.12 0.01]
blue [0.29 0.48 0.36 0.09 0.36 0.48 0.29]
red  [0.01 0.06 0.11 0.09 0.11 0.06 0.01]
blue [0.29 0.55 0.79 0.9  0.79 0.55 0.29]
```

The same two spots, and in the middle the picture turns from red to blue. The order is a part of the picture.

### Rules

- The pixel in row $r$ and column $c$ has the place $(c, r)$: the first number of a place goes to the right, the second one down.
- A smaller depth is nearer. At equal depth, the spot that comes first in the arrays is in front.
- A spot counts at a pixel exactly if $d^2 \le 9$ there.
- Spots may lie partly or completely outside of the picture. There may be none at all.
- For each spot, look only at the part of the picture that it can reach. 2,000 small spots in a picture of 500 by 700 have to take less than 2 seconds.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: two arrays that remember</summary>

Keep the picture so far, `(H, W, 3)`, and the light that is left at each pixel, `(H, W)`, which begins with 1 everywhere. Each spot changes both. In which order?

</details>

<details>
<summary>Hint 2: how far does a spot reach?</summary>

The ellipse $d^2 = 9$ reaches $3\sqrt{\Sigma_{xx}}$ to the left and to the right of its middle, and $3\sqrt{\Sigma_{yy}}$ up and down, however much it is tilted. That gives a box of rows and columns. Cut it off at the border of the picture. What if nothing is left?

</details>

<details>
<summary>Hint 3: all pixels of the box at once</summary>

With `x` as a row and `y` as a column, $d^2 = a x^2 + 2bxy + c y^2$ is an array of the size of the box, where $a, b, c$ are the numbers of $\Sigma^{-1}$. `picture[y0:y1, x0:x1] += …` changes only this part.

</details>

## Theory

### Why the box does not depend on the tilt

How far to the right does the ellipse $d^2 \le 9$ go? Write $\Sigma = M M^\top$. The ellipse is the set of the points $\mu + 3 M e$, where $e$ has at most the length 1. The first coordinate of $M e$ is the product of the first row of $M$ with $e$, and at most the length of this row. The square of that length is $\Sigma_{xx}$. So the ellipse reaches exactly $3\sqrt{\Sigma_{xx}}$ to the right. The entry $\Sigma_{xy}$ tilts it inside of the box and does not move the walls.

### What the cut costs

In two dimensions, the part of a Gaussian that lies outside of $d^2 = 9$ is $e^{-9/2}$, about 1.1%. In exchange, a spot of the size 2 pixels touches a box of 13 by 13 pixels, and not the 350,000 of the whole picture.

## Explanation

The loop goes over the spots, and that is the whole difference to a NeRF. There, each pixel asks along its ray where something is, and most answers are "nothing". Here, each spot says which pixels it touches, and empty space costs nothing.

`kind="stable"` keeps the order of equal depths. Without it, NumPy may swap them, and a picture with two spots at one depth could change from one version of NumPy to the next.

The picture is changed before `left`. The other way around, a spot would be dimmed by itself.

The real program does the same on a graphics card. It cuts the picture into tiles of 16 by 16 pixels, gives each tile the list of the spots that touch it, and sorts all of them once by the depth of their middles. Then the pixels of all tiles are computed at the same time, and a pixel stops when almost no light is left.

A single depth for a whole spot is an approximation. Two large spots that cross each other should be in front of each other in one half each. When the camera turns, the order of the middles flips at one moment, and the picture makes a small jump. In the viewers this is called *popping*.

Every number that goes in has a gradient: places, covariances, colors, opacities. Only the order has none. It is computed anew for each picture and taken as it is.

## Afterwards

<details>
<summary>Why is splatting faster than asking along rays?</summary>

Each spot touches only the pixels in its small box, and empty space costs nothing. A ray has to ask at many places to find out that nothing is there.

</details>

<details>
<summary>How far does an ellipse with the covariance Σ reach to the right, at three sizes?</summary>

$3\sqrt{\Sigma_{xx}}$. The tilt, $\Sigma_{xy}$, does not change that.

</details>

<details>
<summary>Why must the spots be sorted before they are drawn?</summary>

Each one shows only what the nearer ones let through. With another order, the same spots give another picture.

</details>
