---
name: vision-box-iou
title: How well do two boxes agree? (IoU)
tags: [computer-vision, object-detection, broadcasting]
difficulty: Intermediate
---

## Statement

A detector draws a box around a bicycle. Somebody has drawn the right one by hand. How good is the answer? The distance between the corners says little: 5 pixels are nothing for a bus, and everything for a traffic light far away. So one compares areas. How much do the boxes share, out of all that at least one of them covers? This is *intersection over union*:

$$\text{IoU}(a, b) = \frac{\text{area}(a \cap b)}{\text{area}(a) + \text{area}(b) - \text{area}(a \cap b)}$$

It is 1 for equal boxes and 0 for boxes that share nothing, and it does not depend on the size of the image.

Write `box_iou(a, b)`. It compares every box of one list with every box of the other. `a` has the shape $(N, 4)$ and `b` $(M, 4)$. Each row is one box, $(x_1, y_1, x_2, y_2)$: its left, upper, right and lower edge, where $y$ grows downward. The result has the shape $(N, M)$, and row $i$ belongs to box $i$ of `a`.

### Example

Two right boxes against three answers. The first answer is off by 2 of 10 pixels in both directions, and that costs more than half of the score.

```python
right = np.array([[0, 0, 10, 10], [20, 20, 30, 40]])
found = np.array([[2, 2, 12, 12], [0, 0, 5, 10], [20, 20, 30, 30]])
print(box_iou(right, found).round(3))
```

```text output
[[0.471 0.5   0.   ]
 [0.    0.    0.5  ]]
```

### Rules

- Boxes that only touch share nothing: 0.
- A box without area has $x_1 = x_2$ or $y_1 = y_2$. If neither of two boxes has an area, their IoU is 0, without a warning.
- `a` or `b` can be empty. The result is then empty as well, with the shape $(N, M)$.
- Write it without a loop over the boxes. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the piece that both share</summary>

It is a box too. Where does it begin on the left, if one box begins at 0 and the other at 2? Where does it end on the right, if they end at 10 and 12?

</details>

<details>
<summary>Hint 2: boxes that lie apart</summary>

Then the shared piece would end before it begins, and its width is negative. If width *and* height are negative, their product is positive. What has to happen before you multiply?

</details>

<details>
<summary>Hint 3: every box with every other</summary>

`a[:, None, :]` has the shape $(N, 1, 4)$ and `b[None, :, :]` has $(1, M, 4)$. NumPy stretches both to $(N, M, 4)$, and `np.maximum` compares all pairs at once.

</details>

## Theory

### How strict is 0.5?

A detection usually counts as right from an IoU of 0.5 on. That sounds generous. Take a box of the right size and move it by a share $d$ of its side, both to the right and down. The shared piece has the area $(1-d)^2$, and the union $2 - (1-d)^2$:

| moved by | IoU |
| --- | --- |
| 5% | 0.82 |
| 10% | 0.68 |
| 20% | 0.47 |
| 30% | 0.32 |
| 50% | 0.14 |

At 0.5, the limit is 18% of the side. An IoU of 0.9 allows 2.7%: with a box of 100 pixels, less than 3 of them.

## Explanation

The mistake that everybody makes once is `np.maximum(width * height, 0)`. For two boxes that lie apart diagonally, both lengths are negative, the product is positive, and the boxes seem to overlap. So the lengths are cut off at 0 one by one, before the product.

The union is computed from three areas and never as a shape. It is not a box, and nobody needs it.

As a loss for training, IoU has a hole. If the boxes do not touch, it is 0, and it stays 0 if the box moves a little. The gradient does not say in which direction to go. *Generalized* IoU also subtracts the empty share of the smallest box around both, and this share shrinks when the boxes come closer.

`torchvision.ops.box_iou` is the same function. Some old programs compute the width as $x_2 - x_1 + 1$, because they count the pixels on the edge. Their numbers differ a little, and most for small boxes.

## Afterwards

<details>
<summary>Why is a detection judged by IoU, and not by the distance between the corners?</summary>

The same distance is harmless for a large object and fatal for a small one. IoU is a share of areas and does not depend on the size.

</details>

<details>
<summary>What goes wrong if you multiply width and height of the shared piece first, and cut off at 0 afterwards?</summary>

If the boxes lie apart in both directions, both lengths are negative and their product is positive. The function reports an overlap that does not exist.

</details>

<details>
<summary>A box has the right size, and lies a fifth of its side too far right and too far down. Does it count as found at a threshold of 0.5?</summary>

No. It shares 0.64 of its area, and the union is 1.36, which gives 0.47.

</details>
