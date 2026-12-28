---
name: research-unet-skip-concat
title: Down to see what, up to say where, and bridges across (U-Net)
tags: [deep-learning, computer-vision, segmentation]
difficulty: Intermediate
---

## Statement

A doctor wants to know for every pixel of a microscope picture whether it belongs to a cell. A network that makes its maps smaller learns what is there, but the answer has to be as large as the picture. *U-Net* makes the maps small and then large again, and at every size a bridge brings over the fine details from the way down.

Write three functions. Maps are $(C, H, W)$:

- `center_crop(x, H, W)` cuts the middle out of maps, with the height $H$ and the width $W$. If an odd number of rows or columns is left over, the smaller half goes away at the top or at the left.
- `up_step(below, bridge)` is one step up. `below`, $(C_1, h, w)$, is made twice as large: every pixel becomes a square of four. `bridge`, $(C_2, H, W)$, comes from the way down and is at least that large. Crop it to $2h \times 2w$ and put both together, the bridge first: $(C_2 + C_1, 2h, 2w)$.
- `output_size(n, depth)` says how large the answer is for a picture of $n$ by $n$ pixels. The convolutions of the original network have no frame, so each takes away 2 pixels in each direction. On the way down there are `depth` steps: two convolutions, then a pooling that halves the size. At the bottom, there are two convolutions. Then `depth` steps up: the size doubles, and two convolutions follow. If an odd size would have to be halved anywhere, raise a `ValueError`.

### Example

The famous numbers of the paper first. Then a thin line, made small by keeping the mean of each 2 by 2 window, and large again. What does the bridge add?

```python
print("572 pixels in, out:", output_size(572, 4))
line = np.zeros((1, 6, 6))
line[0, [0, 1, 2, 3, 4, 5], [1, 1, 2, 3, 4, 4]] = 4
small = line.reshape(1, 3, 2, 3, 2).mean(axis=(2, 4))
bridge, blurred = up_step(small, line)
print(blurred.astype(int))
print(bridge.astype(int))
```

```text output
572 pixels in, out: 388
[[2 2 0 0 0 0]
 [2 2 0 0 0 0]
 [0 0 2 2 0 0]
 [0 0 2 2 0 0]
 [0 0 0 0 2 2]
 [0 0 0 0 2 2]]
[[0 4 0 0 0 0]
 [0 4 0 0 0 0]
 [0 0 4 0 0 0]
 [0 0 0 4 0 0]
 [0 0 0 0 4 0]
 [0 0 0 0 4 0]]
```

### Rules

- A size that shrinks to 0 or below is a `ValueError` as well.
- `center_crop` with the full size returns the same values.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: where the crop begins</summary>

`(old - new) // 2` rows are left out at the top, and the rest at the bottom.

</details>

<details>
<summary>Hint 2: follow one number</summary>

`output_size` needs no maps at all. Take off 4 for two convolutions, halve, and so on. The network in the paper goes 572, 568, 284, 280, 140, ...

</details>

## Explanation

The two maps at the end tell the same story twice. The blurred one knows roughly where the line runs, and a real network at this depth knows what kind of line it is. The bridge knows the exact pixels, but nothing of their meaning. The next convolution sees both side by side, and can learn "this pixel is bright, and it lies where a cell wall was recognized".

Without the bridges, the network would have to squeeze every detail through the small maps at the bottom. That is what an autoencoder does on purpose, and what makes its pictures soft.

Why the crop? Without a frame, the convolutions eat up the border, so the maps of the way down are larger than those of the way up. In the paper, 572 pixels go in and 388 come out: the answer is for the middle only, and it relies on real pixels everywhere. Large pictures are cut into tiles that overlap. Most versions today put a frame of zeros around instead. Then all sizes agree, the crop does nothing, and it only matters that the size can be halved often enough.

U-Net was made for medicine, where there are few labeled pictures, and won with 30 of them. Later, the same shape became the standard for [taking noise out of pictures](vision-noise-prediction-loss) in diffusion models. There, too, the answer is as large as the question, and every pixel counts.

## Afterwards

<details>
<summary>What do the bridges bring to the way up?</summary>

The exact places. On the way down, the maps get small and lose them, and nothing further below knows them any more.

</details>

<details>
<summary>What is the difference between a bridge here and a shortcut in ResNet?</summary>

ResNet adds the input to the output, and both must have the same number of maps. Here the maps are put side by side, and the next convolution decides how to use them.

</details>

<details>
<summary>Why is the answer of the original network smaller than the picture?</summary>

Its convolutions have no frame, and each one takes one pixel away on every side. So there is an answer only for pixels whose whole surroundings are in the picture.

</details>
