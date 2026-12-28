---
name: vision-history-feature-pyramid-merge
title: Small maps know what, large maps know where (feature pyramid)
tags: [deep-learning, computer-vision, object-detection]
difficulty: Intermediate
---

## Statement

A network for pictures makes its maps smaller from stage to stage. The last, small maps know what is in the picture, but only roughly where. The first, large ones know every edge and its place, but not that it belongs to a car. To find small objects, one needs both. A *feature pyramid* sends the knowledge of the small maps back down, step by step, and adds it to the large ones.

Write three functions:

- `nearest_upsample_2x(x)` makes maps $(C, H, W)$ twice as high and wide, $(C, 2H, 2W)$. Every pixel becomes a square of four equal ones.
- `fpn_merge(higher_res, lower_res, lateral_kernel)` does one step. `higher_res` is $(C_\text{in}, 2H, 2W)$. A convolution of 1 by 1 with `lateral_kernel`, $(D, C_\text{in}, 1, 1)$, brings it to $D$ maps. `lower_res`, $(D, H, W)$, is made twice as large and added.
- `pyramid(stages, lateral_kernels)` does the whole way. `stages` is a list of maps from large to small, each half as high and wide as the one before, with their own numbers of channels. There is one lateral kernel for each. The smallest stage is only convolved, and then one step after the other goes back to the largest. Return the list of all results in the order of `stages`.

`pointwise_conv(x, kernel)` is there for you.

### Example

Three stages with one map each. The smallest one has found something in its lower right corner, the middle one knows a finer place, the largest one a single pixel.

```python
large, middle, small = np.zeros((1, 8, 8)), np.zeros((1, 4, 4)), np.zeros((1, 2, 2))
large[0, 5, 6], middle[0, 2:4, 3], small[0, 1, 1] = 1, 10, 100
one = np.ones((1, 1, 1, 1))
for maps in pyramid([large, middle, small], [one, one, one]):
    print(maps[0].astype(int))
```

```text output
[[  0   0   0   0   0   0   0   0]
 [  0   0   0   0   0   0   0   0]
 [  0   0   0   0   0   0   0   0]
 [  0   0   0   0   0   0   0   0]
 [  0   0   0   0 100 100 110 110]
 [  0   0   0   0 100 100 111 110]
 [  0   0   0   0 100 100 110 110]
 [  0   0   0   0 100 100 110 110]]
[[  0   0   0   0]
 [  0   0   0   0]
 [  0   0 100 110]
 [  0   0 100 110]]
[[  0   0]
 [  0 100]]
```

The pixel with 111 is the only one on which all three agree.

### Rules

- `stages` has at least one entry. With a single one, only the convolution is done.
- All results have $D$ maps, whatever the stages had.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a square of equal pixels</summary>

`x.repeat(2, axis=1)` writes every row twice.

</details>

<details>
<summary>Hint 2: what goes into the next step</summary>

It is the *merged* result of the smaller stage that goes on, not the stage itself. So the knowledge of the smallest one gets down to the largest.

</details>

## Explanation

The convolution of 1 by 1 has a simple job. The stages of a [ResNet](research-resnet-depth-count) have 256, 512, 1024 and 2048 maps, and maps can only be added if there are equally many. After it, all have 256.

Adding is enough, because the two sides say different things about the same place. The upsampled map is blurry, with every value in a block of equal pixels. The lateral one has the details. In the paper, a convolution of 3 by 3 follows after each sum, to smooth the edges of these blocks. It is left out here.

What is gained? A detector can now look for large objects on the small maps and for small ones on the large maps, with the same network for all of them, since every level has the same number of channels and knows the same kind of things. Before, one either used only the last map and missed small objects, or sent the picture through the network in several sizes, which multiplies the time.

A [U-Net](research-unet-skip-concat) has the same shape: down, and up again with connections across. It puts the two sides next to each other instead of adding them, and uses only the largest result, because it wants an answer for every pixel.

## Afterwards

<details>
<summary>What do the small maps know that the large ones do not?</summary>

What is in the picture. They come later in the network and each of their pixels has seen a large part of it. But their pixels are coarse, so they do not know the exact place.

</details>

<details>
<summary>Why is there a convolution of 1 by 1 on each connection?</summary>

The stages have different numbers of maps. To add them, all must be brought to the same number.

</details>

<details>
<summary>On which level does one look for small objects?</summary>

On the largest map, which has the finest places. Through the way back it also knows what the small maps have recognized.

</details>
