---
name: vision-sobel-edge-detection
title: Where the brightness jumps, and in which direction (Sobel)
tags: [computer-vision, image-processing, convolution]
difficulty: Beginner
---

## Statement

A drawing with a few lines is enough to recognize a cup. Much of what we see is in the edges, the places where the brightness changes quickly. To find them, one computes the slope of the brightness in two directions, like the slope of a hillside. The *Sobel filters* do this with nine pixels at a time:

$$K_x = \begin{pmatrix} -1 & 0 & 1 \\ -2 & 0 & 2 \\ -1 & 0 & 1 \end{pmatrix} \qquad K_y = K_x^T$$

Write two functions for a gray picture `img`, $(H, W)$:

- `sobel_gradients(img)` returns the pair $(g_x, g_y)$, both $(H - 2, W - 2)$: the results of the two filters at every place where they fit. $g_x$ is positive where it gets brighter to the right, and $g_y$ where it gets brighter downwards.
- `sobel_edges(img)` returns the pair of the strength $\sqrt{g_x^2 + g_y^2}$ and the direction, both $(H - 2, W - 2)$. The direction is the angle of $(g_x, g_y)$ in degrees, in $(-180, 180]$: 0 is to the right, and 90 is down.

`conv2d_single_filter(image, kernel)` is there for you. It lays the filter on the picture without turning it around.

### Example

A bright square on a dark ground.

```python
img = np.zeros((8, 8), dtype=np.uint8)
img[2:6, 2:6] = 10
strength, direction = sobel_edges(img)
print(strength.round().astype(int))
print("left edge", direction[2, 0], " top edge", direction[0, 2])
print("right edge", direction[2, 5], " bottom edge", direction[5, 2])
```

```text output
[[14 32 40 40 32 14]
 [32 42 40 40 42 32]
 [40 40  0  0 40 40]
 [40 40  0  0 40 40]
 [32 42 40 40 42 32]
 [14 32 40 40 32 14]]
left edge 0.0  top edge 90.0
right edge 180.0  bottom edge -90.0
```

### Rules

- `img` can hold whole numbers without a sign, as in a file. The results hold floats.
- Where the strength is 0, the direction has no meaning. The tests do not look at it.
- `img` is not changed.

### Hints

<details>
<summary>Hint 1: an angle from two numbers</summary>

`np.arctan2(g_y, g_x)` knows all four quarters of the circle, unlike $\arctan(g_y / g_x)$, and it needs no division. It returns radians.

</details>

<details>
<summary>Hint 2: numbers without a sign</summary>

`uint8` cannot be negative. Turn the picture into floats before you subtract anything.

</details>

## Theory

### Two jobs in one filter

$K_x$ is a product of a column and a row:

$$K_x = \begin{pmatrix} 1 \\ 2 \\ 1 \end{pmatrix} \begin{pmatrix} -1 & 0 & 1 \end{pmatrix}$$

The row is the slope: the pixel to the right minus the one to the left. The column is a small blur along the other direction. A slope alone reacts to every bit of noise, since it subtracts neighbors that are both noisy. Averaging three rows, with the middle one counting double, calms it. An edge that runs from top to bottom is the same in all three rows, so it is not blurred away.

On a ramp that gets brighter by 1 with each pixel, $g_x$ is $2 \cdot (1 + 2 + 1) = 8$. Whoever wants the slope itself divides by 8.

## Explanation

The strength comes in a band that is two pixels wide, on both sides of the jump. The filter sees the jump from either side. Programs that want thin lines go on from here: among the neighbors along the *direction*, they keep only the strongest one. This is the second step of the Canny method.

The direction is at a right angle to the edge. It points to the brighter side, uphill. That is why the left and the right edge of the square have opposite directions. Counted over a small area, these directions are a good description of a form, and for ten years before neural networks they were the best one for finding people in photos.

Nobody tells a neural network about these filters. But after training on pictures, many filters of the first layer look like them: a bright and a dark half side by side, in all directions. This is one of the most repeated findings of the field.

## Afterwards

<details>
<summary>In which direction does the gradient point at an edge?</summary>

At a right angle to it, towards the brighter side.

</details>

<details>
<summary>Why does the filter have three rows and not only one?</summary>

The slope is computed in the row. The other two rows average along the edge, so that noise in single pixels counts less.

</details>

<details>
<summary>What does the filter give on an even area, whatever its brightness is?</summary>

Zero. Its weights add up to 0, so only differences count.

</details>
