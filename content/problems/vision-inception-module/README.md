---
name: vision-inception-module
title: Four views at once, and cheap ones (Inception, GoogLeNet)
tags: [deep-learning, computer-vision, convolution, efficiency]
difficulty: Intermediate
---

## Statement

How large should a filter be? A face can fill the picture or a corner of it, so there is no right answer for all pictures. GoogLeNet does not decide. Its *Inception* module looks with filters of 1 by 1, 3 by 3 and 5 by 5 at the same time and puts all maps side by side. This would be far too expensive, if a small trick did not make it cheap.

The module has four branches. All read the same `x`, $(C, H, W)$, and keep $H$ and $W$:

1. a convolution of 1 by 1, `"one"`,
2. a convolution of 1 by 1, `"reduce3"`, that makes few maps, and then one of 3 by 3, `"three"`,
3. the same with `"reduce5"` and 5 by 5, `"five"`,
4. the maximum over windows of 3 by 3, and then a convolution of 1 by 1, `"pool"`.

Write three functions:

- `same_conv(x, kernel)` puts a frame of zeros around the maps, so that the size stays, applies the filters, $(C_\text{out}, C_\text{in}, k, k)$ with an odd $k$, and then a ReLU.
- `inception(x, kernels)` returns the maps of all four branches in this order, one behind the other. `kernels` is a dictionary with the six names above. Every convolution is a `same_conv`. In branch 4, the frame around the maps must never win: it consists of $-\infty$.
- `weights(shapes)` returns the number of learned numbers for a dictionary with the shape of each kernel. Each filter has one bias.

`conv2d_im2col(image, kernel)` applies many filters to many maps, without a frame.

### Example

The numbers of the first module of GoogLeNet, 192 maps in and 256 out. Then the same module without the two reductions.

```python
shapes = {"one": (64, 192, 1, 1), "pool": (32, 192, 1, 1),
          "reduce3": (96, 192, 1, 1), "three": (128, 96, 3, 3),
          "reduce5": (16, 192, 1, 1), "five": (32, 16, 5, 5)}
rng = np.random.default_rng(0)
kernels = {name: rng.normal(size=shape) for name, shape in shapes.items()}
print(inception(rng.normal(size=(192, 7, 7)), kernels).shape)
direct = {"one": (64, 192, 1, 1), "pool": (32, 192, 1, 1),
          "three": (128, 192, 3, 3), "five": (32, 192, 5, 5)}
print(f"{weights(shapes):,} against {weights(direct):,} without reductions")
```

```text output
(256, 7, 7)
163,696 against 393,472 without reductions
```

### Rules

- The four branches can have different numbers of filters. The kernels of 3 by 3 and 5 by 5 fit to the reductions before them.
- `inception` leaves out the biases. `weights` counts them.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: how wide is the frame?</summary>

A filter of $k$ pixels takes away $k - 1$. For an odd $k$, a frame of $k // 2$ on each side gives it back.

</details>

<details>
<summary>Hint 2: the maximum with the size kept</summary>

Pad with $-\infty$, and use `np.lib.stride_tricks.sliding_window_view(padded, (3, 3), axis=(1, 2))`. It has the shape $(C, H, W, 3, 3)$. A frame of zeros would be wrong, because zero is larger than negative values.

</details>

## Explanation

Each branch does what it does best. The 1 by 1 filters look at single pixels, the 5 by 5 ones at larger forms, and the maximum keeps what was already found. The next layer sees all of it and learns what to use.

The price is in the maps that go in. A filter of 5 by 5 on 192 maps has 4,800 weights. If a [convolution of 1 by 1](vision-modern-pointwise-conv) first mixes the 192 maps down to 16, it has 400. The module does with 163,696 numbers what would take more than twice as many otherwise, and the ratio grows in the later modules, where the maps are more numerous. What the reduction throws away can be learned: maps that say nearly the same are mixed into one. It also adds a ReLU, so each branch gets a layer deeper.

GoogLeNet stacks nine of these modules and ends with a [mean over each map](vision-network-in-network). It has 22 layers and fewer than 7 million weights, while VGG-16 of the same year has [138 million](research-vgg-conv-macs).

A network this deep was hard to train in 2014, before the shortcuts of ResNet. So the authors attached two small additional classifiers in the middle and added their losses with the weight 0.3 during the training. In this way the early layers got a gradient from close by. At the end these parts were thrown away. Later experiments showed that they help little early in the training, and act more like a regularization.

## Afterwards

<details>
<summary>What do the convolutions of 1 by 1 do in front of the large filters?</summary>

They mix the many maps down to few. A filter of 5 by 5 then has 25 weights for each of 16 maps instead of each of 192.

</details>

<details>
<summary>Why can the results of the four branches be put side by side?</summary>

All of them keep the height and the width. Only the number of maps differs, and along this axis they are joined.

</details>

<details>
<summary>Why is the frame for the maximum not made of zeros?</summary>

At the border, a zero would win against negative values, although it is not in the picture. With $-\infty$, only real pixels count.

</details>
