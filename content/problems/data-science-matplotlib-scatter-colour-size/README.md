---
name: data-science-matplotlib-scatter-colour-size
title: Forty thousand points, one black spot (overplotting)
tags: [visualization, matplotlib]
difficulty: Intermediate
---

## Statement

With a few hundred points, a scatter plot is the best picture of two columns. With forty thousand, the points cover each other, and where a hundred lie on top of each other it is as black as where three do. In the left picture, a sensor has written down the same wrong pair thousands of times. One does not see it.

![The same points as a scatter plot and as counts in small boxes](plot.svg)

The remedy is to count: divide the plane into small boxes, and color each one by how many points are in it. Write two functions.

- `count_boxes(x, y, cells)` divides the range of `x`, from the smallest to the largest value, into `cells` boxes of the same width, and the range of `y` in the same way. It returns `(x_edges, y_edges, counts)`. The edges have the shape $(\text{cells} + 1,)$. `counts` has the shape $(\text{cells}, \text{cells})$, and `counts[i, j]` is the number of points in row `i`, along y, and column `j`, along x.
- `heat(ax, x, y, cells)` draws the counts into `ax` with `ax.pcolormesh` and returns what that returns. Boxes without points stay empty, without any color. The colors follow the logarithm of the counts, with `norm=LogNorm()`.

### Example

```python
import matplotlib.pyplot as plt

rng = np.random.default_rng(0)
x = np.concatenate([rng.normal(0, 1, 38_000), np.full(2000, 1.21)])
y = np.concatenate([rng.normal(0, 1, 38_000), np.full(2000, -0.83)])
x_edges, y_edges, counts = count_boxes(x, y, 60)
row, column = np.unravel_index(counts.argmax(), counts.shape)
print(counts.max(), np.median(counts[counts > 0]))
print(f"x from {x_edges[column]:.2f} to {x_edges[column + 1]:.2f},"
      f" y from {y_edges[row]:.2f} to {y_edges[row + 1]:.2f}")
fig, ax = plt.subplots()
mesh = heat(ax, x, y, 60)
print(mesh.get_array().count(), "of", counts.size, "boxes have a color")
```

```text output
2040 9.0
x from 1.20 to 1.35, y from -0.89 to -0.76
1661 of 3600 boxes have a color
```

### Rules

- A point on an edge belongs to the box to its right or above, and the largest value to the last box, as in `np.histogram2d`.
- The empty boxes are given to `pcolormesh` as masked values, for example with `np.ma.masked_equal(counts, 0)`.
- `x` and `y` each have at least two different values.

### Hints

<details>
<summary>Hint 1: which axis comes first?</summary>

`np.histogram2d(x, y, cells)` returns the counts with x along the *first* axis. A picture has its rows along y. What has to be done with the array in between?

</details>

<details>
<summary>Hint 2: a picture whose mistake one cannot see</summary>

If the counts are turned the wrong way, the picture still looks like data. Try it with points for which you know the answer: three at the lower right, one at the upper left.

</details>

## Theory

### Counts need a logarithm

One box has 2,000 points, and half of the others have fewer than 10. With an ordinary scale of colors, the one box is bright, and all others are equally dark: the outlier uses up all colors. The logarithm gives as much room to the step from 1 to 10 as to that from 100 to 1,000.

A box without a point is something other than one with one point. So it gets no color at all, and one sees where the data end.

### Smaller remedies

With some thousand points, small and transparent ones are enough: `ax.scatter(x, y, s=4, alpha=0.1, linewidths=0)`. Where ten lie on top of each other, it is dark. This helps until about a hundred lie on each other, and then all is black again.

## Explanation

The most frequent mistake is the turned array. NumPy counts along x first, matplotlib draws the first axis upwards. If one forgets `.T`, the picture is mirrored at the diagonal, and with a round cloud nobody notices it. Our cloud is round, and the wrong pair would stand at (-0.83, 1.21).

`ax.hexbin(x, y, gridsize=60, bins="log")` does all of this in one call, with hexagons in place of squares. Their centers have the same distance from all neighbors, so the eye does not see lines that are none.

Colors for counts should go in one direction from dark to bright, as matplotlib's `viridis` does. In a rainbow, yellow is the brightest color and lies in the middle, and one sees edges where there are none.

## Afterwards

<details>
<summary>What is wrong with a scatter plot of a hundred thousand points, and what can one do?</summary>

The points cover each other, so one cannot see where most of them are. One counts the points in small boxes and colors the boxes, with a logarithmic scale.

</details>

<details>
<summary>Counts from np.histogram2d are drawn with pcolormesh. What has to be done first?</summary>

The array has to be transposed. NumPy has x along the first axis, and the picture has y along the first axis.

</details>
