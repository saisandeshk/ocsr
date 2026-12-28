---
name: vision-bilinear-resize
title: Between four pixels (bilinear interpolation)
tags: [computer-vision, image-processing, interpolation]
difficulty: Intermediate
---

## Statement

A picture has values only at whole places. Whoever resizes, turns or bends it needs values in between. *Bilinear interpolation* mixes the four pixels around a place, and the nearer ones count more. The mixing is the smaller part of the work. The harder question is where exactly the new pixels lie.

The center of pixel $(i, j)$ is at the place $(i, j)$, so whole numbers are centers. Write two functions:

- `sample(img, y, x)` returns the values of a picture, $(H, W)$, at any places. `y` and `x` are arrays of the same shape with the rows and columns, as floats, and the result has this shape too. With $t = y - \lfloor y \rfloor$ and $u = x - \lfloor x \rfloor$, the four pixels around the place count

$$(1-t)(1-u), \qquad (1-t)\,u, \qquad t\,(1-u), \qquad t\,u$$

  for top left, top right, bottom left and bottom right. A place outside of the picture is first moved to the nearest place inside, between 0 and $H - 1$, and between 0 and $W - 1$.
- `bilinear_resize(img, out_h, out_w)` returns the picture in a new size. Both pictures cover the same area. The pixel is a small square, not a point, so row $i$ of the new picture has its center in the old one at

$$y_i = \left(i + \tfrac{1}{2}\right) \frac{H}{\text{out\_h}} - \tfrac{1}{2}$$

  and the same holds for the columns.

### Example

```python
img = np.array([[0.0, 10.0], [20.0, 30.0]])
print(sample(img, np.array([0.0, 0.5, 0.25, 9.0]), np.array([1.0, 0.5, 0.0, -3.0])))
print(bilinear_resize(img, 4, 4))
row = np.array([[0.0, 0, 8, 0, 0]])
naive = np.arange(10) * 5 / 10
print("with halves:   ", bilinear_resize(row, 1, 10)[0])
print("without halves:", sample(row, np.zeros(10), naive))
```

```text output
[10. 15.  5. 20.]
[[ 0.   2.5  7.5 10. ]
 [ 5.   7.5 12.5 15. ]
 [15.  17.5 22.5 25. ]
 [20.  22.5 27.5 30. ]]
with halves:    [0. 0. 0. 2. 6. 6. 2. 0. 0. 0.]
without halves: [0. 0. 0. 4. 8. 4. 0. 0. 0. 0.]
```

The bright pixel is in the middle of the row. Without the halves, it moves to the left.

### Rules

- `img` can hold whole numbers. The result holds floats.
- `y` and `x` can have any shape, such as a table $(\text{out\_h}, \text{out\_w})$.
- A new size equal to the old one gives the same picture.
- `img`, `y` and `x` are not changed.

### Hints

<details>
<summary>Hint 1: the neighbor to the right may not exist</summary>

At the last column, $\lfloor x \rfloor + 1$ is outside. There $u = 0$, so any valid column will do: use `np.minimum(x0 + 1, W - 1)`.

</details>

<details>
<summary>Hint 2: all places of the new picture</summary>

`np.meshgrid(rows, columns, indexing="ij")` turns the rows and the columns into two tables, and `sample` does the rest.

</details>

## Theory

### Where the halves come from

Let a picture cover the area from 0 to 1. With $n$ pixels, each is $1/n$ wide, and pixel $i$ has its center at $(i + \frac{1}{2})/n$. The new pixel $i$ of $m$ is at $(i + \frac{1}{2})/m$. Its place $y$ in the old numbering fulfils

$$\frac{y + \frac{1}{2}}{n} = \frac{i + \frac{1}{2}}{m} \quad \Longrightarrow \quad y = \left(i + \tfrac{1}{2}\right) \frac{n}{m} - \tfrac{1}{2}$$

Leaving out the halves aligns the left borders of the first pixels instead of the areas. The picture then moves by $\frac{1}{2} (\frac{n}{m} - 1)$ old pixels. That is a fraction of a pixel, and nobody notices it in a photo. But if a network marks objects on a map that is 32 times smaller, and the marks are put back in this way, they are off by up to 16 pixels.

## Explanation

Different libraries have made different choices here, and older versions of several well-known ones left out the halves. If a model gives slightly worse results in another program, the resizing is one of the first suspects. The function in PyTorch has the switch `align_corners` for it. Your function does what it does with `False`.

There is a trap when pictures get smaller. Each new pixel still looks at four old ones, even if the picture shrinks to a tenth. Then most pixels are never read, and thin lines vanish or fine patterns turn into false ones. So before shrinking a lot, one [blurs](vision-gaussian-blur) or takes [means over windows](vision-pool-average).

`sample` is useful far beyond resizing. Whenever places are computed that are no whole numbers, one needs it: for turning a picture, for correcting a lens, or for cutting a box out of a feature map in a detector. It is also linear in the four pixels, so gradients can go back through it.

## Afterwards

<details>
<summary>Where do the halves in the formula come from?</summary>

A pixel is a square, and its center is half a pixel from its border. The formula makes both pictures cover the same area, not the first centers fall together.

</details>

<details>
<summary>What goes wrong if a photo is made ten times smaller with bilinear interpolation alone?</summary>

Each new pixel reads only four old ones, and most are skipped. Fine details vanish or make false patterns. Blurring first helps.

</details>

<details>
<summary>How much does each of the four pixels count at the exact middle between them?</summary>

One quarter each.

</details>
