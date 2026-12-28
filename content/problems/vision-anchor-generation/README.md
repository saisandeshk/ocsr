---
name: vision-anchor-generation
title: Boxes on a grid, before anyone has looked (anchors)
tags: [computer-vision, object-detection, broadcasting]
difficulty: Intermediate
---

## Statement

A network gives a fixed number of outputs, and an image has any number of objects, in any size. The way out: lay thousands of boxes over the image beforehand, in the same way for every image. These are the *anchors*. For each one, the network only has to say whether something is in it, and [how the box should be moved](vision-box-encode-decode) to fit.

The network has made a map of `fh` by `fw` cells from the image. One cell stands for `stride` by `stride` pixels. In the center of each cell, all shapes are placed: every scale with every ratio. A shape with the scale $s$ and the ratio $r$ has

$$\text{area} = s^2, \qquad \frac{\text{height}}{\text{width}} = r$$

- `generate_anchors(fh, fw, stride, scales, ratios)` returns all anchors as rows $(x_1, y_1, x_2, y_2)$ in pixels of the image, with the shape $(\text{fh} \cdot \text{fw} \cdot S \cdot R, 4)$ for $S$ scales and $R$ ratios.
- `lies_inside(anchors, height, width)` returns an array of `bool`, $(A,)$: does the anchor lie completely in an image of this size? Its edges may lie on those of the image.

### Example

First a grid of one row and two cells, with a square and a box that is four times as high as it is wide. Then the numbers of a real detector, for an image of 600 by 1000 pixels. Fewer than four in ten anchors lie inside.

```python
print(generate_anchors(1, 2, stride=16, scales=[8], ratios=[1.0, 4.0]))
many = generate_anchors(37, 62, 16, scales=[128, 256, 512], ratios=[0.5, 1, 2])
print(many.shape, lies_inside(many, 600, 1000).sum())
```

```text output
[[ 4.  4. 12. 12.]
 [ 6.  0. 10. 16.]
 [20.  4. 28. 12.]
 [22.  0. 26. 16.]]
(20646, 4) 8044
```

### Rules

- The center of cell (row $i$, column $j$) lies at $x = (j + 0.5) \cdot \text{stride}$, $y = (i + 0.5) \cdot \text{stride}$.
- The order: cell by cell, along the first row, then the second. In each cell scale by scale, and for each scale ratio by ratio.
- Anchors that reach out of the image stay in the result, with negative numbers where it happens.
- `scales` and `ratios` are lists.

### Hints

<details>
<summary>Hint 1: from area and ratio to the sides</summary>

You know $w \cdot h = s^2$ and $h = r \cdot w$. Put the second into the first, and solve for $w$.

</details>

<details>
<summary>Hint 2: half to the left, half to the right</summary>

First make a table of all shapes, $(S \cdot R, 4)$, for a center at $(0, 0)$. An anchor is such a row plus the center of its cell. Which four numbers do you have to add?

</details>

<details>
<summary>Hint 3: every cell with every shape</summary>

Centers of the shape $(\text{cells}, 1, 4)$ plus shapes $(1, S \cdot R, 4)$ give $(\text{cells}, S \cdot R, 4)$. Laid out flat, the last axis but one runs fastest. Is that the order that is asked for?

</details>

## Explanation

The sides are $w = s / \sqrt{r}$ and $h = s \sqrt{r}$. Whoever multiplies only the height by $r$ gets boxes with the right ratio and other areas: the shapes of one scale would then have different sizes.

The order looks like a detail and is the heart of the matter. The network gives its answers as an array of numbers without any names. Answer 4,711 belongs to anchor 4,711, and to nothing else. If the network lays its outputs out in another order than the anchors, nothing crashes, and it learns very little.

The numbers of the example are those of Faster R-CNN from 2015. In its training, the anchors that cross the border of the image are left out, more than half of all. Newer detectors use maps of several resolutions, with one scale for each: small anchors on the fine map, large ones on the coarse one. Others have no anchors at all: each cell says how far away the four edges are.

## Afterwards

<details>
<summary>What are anchors for?</summary>

They turn "find any number of objects" into a fixed number of questions. For each box that was laid out beforehand, the network says whether an object is in it, and how the box has to be corrected.

</details>

<details>
<summary>An anchor has the scale 100 and the ratio 4, height to width. How large is it?</summary>

50 wide and 200 high. The area is $100^2$, whatever the ratio.

</details>

<details>
<summary>What happens if the anchors come in another order than the outputs of the network?</summary>

No error appears. The answers are matched with the wrong boxes, and the training teaches nonsense.

</details>
