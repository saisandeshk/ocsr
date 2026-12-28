---
name: vision-box-encode-decode
title: Say how the box should move, not where it is
tags: [computer-vision, object-detection, regression]
difficulty: Intermediate
---

## Statement

A detector starts from [boxes that were laid out beforehand](vision-anchor-generation) and corrects them. In which numbers should it say the correction? "12 pixels to the right" is a lot for a small box and nothing for a large one. The usual answer measures everything by the box itself: "a quarter of your width to the right, and twice as wide".

Let the box to start from have the center $(x_a, y_a)$, the width $w_a$ and the height $h_a$, and the right one $(x, y)$, $w$ and $h$. The four numbers that lead from one to the other are

$$d_x = \frac{x - x_a}{w_a}, \qquad d_y = \frac{y - y_a}{h_a}, \qquad d_w = \ln \frac{w}{w_a}, \qquad d_h = \ln \frac{h}{h_a}$$

- `encode_boxes(gt, anchors)` returns the four numbers $(d_x, d_y, d_w, d_h)$ for each pair. This is what the network has to learn.
- `decode_boxes(deltas, anchors)` goes the other way: it applies what the network says to the anchors, and returns boxes.

All arrays are $(N, 4)$, and row $i$ belongs to row $i$. Boxes are $(x_1, y_1, x_2, y_2)$.

### Example

The second pair is the first one, ten times as large and at another place. The numbers are the same.

```python
anchors = np.array([[0, 0, 10, 20], [500, 500, 600, 700]])
gt = np.array([[5, 0, 15, 40], [550, 500, 650, 900]])
deltas = encode_boxes(gt, anchors)
print(deltas.round(3))
print(decode_boxes(deltas, anchors).round(3))
wild = np.array([[0.0, 0.0, 20.0, 0.0]])
print(decode_boxes(wild, anchors[:1]).round(3))
```

```text output
[[0.5   0.5   0.    0.693]
 [0.5   0.5   0.    0.693]]
[[  5.   0.  15.  40.]
 [550. 500. 650. 900.]]
[[-307.5    0.   317.5   20. ]]
```

### Rules

- A network that has learned nothing yet can say 20, and $e^{20}$ is 485 million. So `decode_boxes` treats a $d_w$ or $d_h$ above $\ln 62.5$ as $\ln 62.5$: no box becomes more than 62.5 times as wide or as high. There is no such limit in the other direction, and none in `encode_boxes`.
- All boxes have a width and a height above 0. The boxes can be whole numbers, and the results are floats.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: two ways to write a box</summary>

Both functions need the center and the size of the anchors. Write a small helper for it. The center is $x_1 + w / 2$.

</details>

<details>
<summary>Hint 2: the way back</summary>

Solve the four formulas for $x$, $y$, $w$ and $h$. What undoes a logarithm? At the end, the box needs its corners again.

</details>

## Theory

### Why the logarithm?

The width of a box can never be negative, but a network can say any number. The exponential function turns each number into a positive factor. It also makes both directions fair: twice as wide is $+0.693$, half as wide $-0.693$. With the plain factor, one would be 1 away from "no change", and the other 0.5, and a mistake in one direction would cost more than in the other.

### Why divide by the size?

One set of weights serves all places and all sizes. If the numbers depended on where the anchor lies, the network would need to know this, and a convolution does not. Measured by the anchor, the same picture asks for the same answer, whether it is small or large, left or right.

## Explanation

The two functions undo each other, up to the limit. Tests of this kind are worth writing whenever something is packed and unpacked: they find a swapped $x$ and $y$ at once, unless both functions swap them. So the values of one direction have to be compared with a computation by hand as well.

The four numbers are small, but not equally small. A shift by 0.1 is common, a change of the size by 0.2 too. Many programs divide them by fixed numbers such as 0.1, 0.1, 0.2, 0.2, so that all four spread by about 1, and the loss takes each of them seriously. In torchvision these are the `weights` of its `BoxCoder`, and the limit is there too, as `bbox_xform_clip = math.log(1000 / 16)`.

What is learned this way is a correction. If the anchor lies far from the object, the correction is large and hard to guess. That is why only anchors that [overlap an object well](vision-anchor-matching) learn from it.

## Afterwards

<details>
<summary>Why does a detector not predict the corners of a box in pixels?</summary>

The same picture would then need another answer at every place and in every size. Measured by the anchor, the answer is the same everywhere, and one set of weights is enough.

</details>

<details>
<summary>What does the logarithm of the width do for the network?</summary>

Any number that it says becomes a positive width, and twice as wide is as far from "no change" as half as wide.

</details>

<details>
<summary>Why is the change of the size limited when the box is computed?</summary>

The number goes through an exponential function. An untrained network that says 20 would make a box 485 million times as wide, and what follows overflows.

</details>
