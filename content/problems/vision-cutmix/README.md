---
name: vision-cutmix
title: A piece of another picture
tags: [deep-learning, computer-vision, augmentation]
difficulty: Intermediate
---

## Statement

[Mixup](vision-mixup) lays two images over each other, and the result looks like nothing in the world. *CutMix* cuts a rectangle out of one image and pastes it into the other. Every pixel is a real one, and the network has to recognize a dog by its ear, because the head may be covered by a cat. The label is mixed by area: if the piece covers a quarter, a quarter of the answer is its class.

Write three functions.

`cutmix_box(H, W, lam, cy, cx)` returns the rectangle `(y1, y2, x1, x2)`, which covers the rows from `y1` up to, but not including, `y2`, and the columns likewise. $\lambda$ is the share that the *first* image should keep. So the piece should have the share $1 - \lambda$ of the area, with the proportions of the image: its height is $h = \lfloor H \sqrt{1 - \lambda} \rfloor$ and its width $w = \lfloor W \sqrt{1 - \lambda} \rfloor$. Its middle is at $(c_y, c_x)$, and it reaches from $c_y - \lfloor h / 2 \rfloor$ to $c_y + \lfloor h / 2 \rfloor$, likewise for the width. What sticks out of the image is cut off.

`cutmix(img_a, img_b, box)` returns a copy of `img_a` in which this rectangle comes from `img_b`. The images are $(H, W)$ or $(H, W, C)$.

`adjusted_lambda(box, H, W)` returns the share of the image that *really* still comes from `img_a`.

### Example

In the middle, the piece has a quarter of the area, as asked for. In the corner, most of it is cut off, and the label has to know.

```python
for cy, cx in ((4, 4), (0, 0)):
    box = cutmix_box(8, 8, 0.75, cy, cx)
    print(box, adjusted_lambda(box, 8, 8))
print(cutmix(np.zeros((4, 4), int), np.ones((4, 4), int), (0, 2, 1, 4)))
```

```text output
(2, 6, 2, 6) 0.75
(0, 2, 0, 2) 0.9375
[[0 1 1 1]
 [0 1 1 1]
 [0 0 0 0]
 [0 0 0 0]]
```

### Rules

- The four numbers of the rectangle are plain whole numbers. A $\lambda$ of 1 gives an empty rectangle, and nothing is pasted.
- `img_a` and `img_b` are not changed.

### Hints

<details>
<summary>Hint 1: why the root</summary>

If a square has a quarter of the area, how long are its sides compared to the whole?

</details>

<details>
<summary>Hint 2: cutting off</summary>

A number that has to stay between 0 and $H$: `min(max(y, 0), H)`.

</details>

<details>
<summary>Hint 3: the true share</summary>

Work it out from the four numbers, not from $\lambda$.

</details>

## Theory

### Why the label has to be worked out again

The middle is drawn anywhere in the image. Near the edge, part of the rectangle lies outside. In the corner of the example, three quarters of the piece are lost: 6% of the image are new and not 25%. With the original $\lambda$, the network would be told that there is a quarter of a cat in a picture that shows hardly any of it.

Even in the middle, rounding makes the piece a little smaller than asked. The area that was really pasted is the only honest number.

### What it is good for

A classifier likes to look at the one feature that is enough, the face of the dog. If the face is covered often, it also has to learn the paws and the coat. It then finds dogs that look the other way. Networks trained with CutMix are also better at saying *where* something is, although nobody told them.

The piece may contain only background, and then the label claims a cat that cannot be seen. In practice, this noise does less harm than the method does good.

## Explanation

`int(H * math.sqrt(1 - lam))` rounds down, for both sides separately.

The copy comes first: `out = img_a.copy()`, and then a single slice assignment. For color images the same line works, because the last axis is left out and taken as a whole.

`1 - (y2 - y1) * (x2 - x1) / (H * W)` is the share of the first image. This is the $\lambda$ that goes into the loss.

## Afterwards

<details>
<summary>Why is the share of the labels computed again after the rectangle has been cut?</summary>

Parts of it can lie outside of the image, and sides are rounded. The label should say what is really there.

</details>

<details>
<summary>What does CutMix teach that ordinary training does not?</summary>

To recognize something by any of its parts, since the most telling one is often covered.

</details>
