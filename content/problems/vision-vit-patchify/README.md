---
name: vision-vit-patchify
title: A picture as a sentence
tags: [vision, transformers, numpy]
difficulty: Intermediate
---

## Statement

A transformer reads a row of vectors. In a text, they stand for words. For a picture, one cuts it into small squares, called *patches*, and lays the pixels of each one out as a row of numbers. A picture of 224 by 224 pixels in patches of 16 by 16 becomes a sentence of 196 "words" with 768 numbers each.

- `patchify(image, p)` cuts an image $(C, H, W)$ into squares of $p$ by $p$ pixels. $H$ and $W$ are multiples of $p$. The result has the shape $(N, C p^2)$, with $N = \frac Hp \cdot \frac Wp$. The patches come in the order in which one reads: from left to right, then from top to bottom. Within a patch, first come all pixels of the first channel, row by row, then those of the second, and so on.
- `unpatchify(patches, p, height)` puts the image together again, $(C, H, W)$. `height` is $H$. The number of channels and the width follow from the shape.

### Example

A picture of 4 by 6 pixels with one channel. Then three of its six patches are blacked out, as in a training where a model has to guess what is missing.

```python
image = np.arange(24).reshape(1, 4, 6)
patches = patchify(image, 2)
print(patches)
patches[[1, 3, 4]] = 0
print(unpatchify(patches, 2, height=4)[0])
```

```text output
[[ 0  1  6  7]
 [ 2  3  8  9]
 [ 4  5 10 11]
 [12 13 18 19]
 [14 15 20 21]
 [16 17 22 23]]
[[ 0  1  0  0  4  5]
 [ 6  7  0  0 10 11]
 [ 0  0  0  0 16 17]
 [ 0  0  0  0 22 23]]
```

### Rules

- Both functions keep the type of the numbers.
- No loop over patches or pixels: a picture of 2,048 by 2,048 pixels takes less than a second.
- What is passed in stays as it is.

### Hints

<details>
<summary>Hint 1: give each patch its own axes</summary>

The axis with $H$ entries can be seen as two axes: which row of patches, and which row within the patch. `reshape` can split it, because entries that lie next to each other stay so. The same goes for $W$. Which five axes do you have then?

</details>

<details>
<summary>Hint 2: bring them into order</summary>

At the end, the two axes that say *which* patch have to stand in front, and the three that say where in the patch at the end. That is what `transpose` does. After that, `reshape` can join them.

</details>

<details>
<summary>Hint 3: the way back</summary>

Do the same steps in the reverse order. Which order of axes undoes your `transpose`?

</details>

## Theory

### Why reshape alone is not enough

An array lies in memory as one long row, and `reshape` never moves anything in it. Of a picture with 6 pixels in each row, the first four numbers are 0, 1, 2, 3: a piece of the top row, and no square. The first patch is 0, 1, 6, 7. So the numbers have to be moved, and that takes a `transpose` between two reshapes.

The mistake leaves no trace in the shape. `image.reshape(N, C * p * p)` has the right size and works in training as well, only worse: the model gets thin strips in place of squares.

### What the size of the patches costs

Half the side length makes four times as many patches, and attention compares each with each: sixteen times the work. In return, the model sees finer details. That is why the size stands in the names of such models: ViT-B/16 has patches of 16 by 16 pixels, and ViT-B/32 has a quarter as many.

## Explanation

`einops` writes the same in one line that reads like the drawing: `rearrange(x, "c (h p1) (w p2) -> (h w) (c p1 p2)", p1=p, p2=p)`.

The model does not learn from this order where a patch was. For attention, a sentence is a set. So each patch gets a [vector for its position](vision-vit-cls-position-embedding), and the order only has to be the same every time.

Hiding patches is a way to train without labels: three quarters are left out, and a small second model has to paint them from the rest. For that, `unpatchify` turns the guessed rows into a picture again.

## Afterwards

<details>
<summary>Why can an image not be cut into patches with a single reshape?</summary>

Reshape keeps the order in memory, and there the pixels of one row lie next to each other. A square consists of pieces from several rows. They have to be brought together by a transpose.

</details>

<details>
<summary>What happens to the cost of attention if the side of the patches is halved?</summary>

There are four times as many patches, and each is compared with each: about sixteen times as much.

</details>
