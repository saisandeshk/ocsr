---
name: vision-cnn-stack-blocks
title: Blocks in a row see more and more
tags: [deep-learning, computer-vision, cnn]
difficulty: Intermediate
---

## Statement

A pattern of 3 by 3 pixels can find an edge, and never a face. A network of such small patterns recognizes faces all the same, because the second block looks at the results of the first, and each of these already stands for a larger piece of the image. How large the piece is that one number at the end depends on is called its receptive field.

**The row.** `stack_cnn_blocks(image, kernels, pool_size=2)` passes an image `(C, H, W)` through one [block](vision-cnn-one-block) for each kernel in the list, and returns the last result.

**The field.** `receptive_field(kernel_sizes, pool_size=2)` takes the side lengths of the patterns, one for each block, and returns the side length of the piece of the image that one number of the last result depends on.

```text
kernel_sizes = [3], pool_size = 2

result            1 number
before pooling    2 x 2
before the conv   4 x 4 pixels of the image
```

The starter brings `cnn_block(image, kernel, pool_size)` along: a convolution without padding, ReLU, and pooling with areas side by side.

### Example

One block sees 4 pixels, and each further one about twice as many as before.

```python
rng = np.random.default_rng(0)
kernels = [rng.normal(size=(8, 3, 3, 3)), rng.normal(size=(16, 8, 3, 3))]
print(stack_cnn_blocks(rng.normal(size=(3, 14, 14)), kernels).shape)
print([receptive_field([3] * blocks) for blocks in range(5)])
```

```text output
(16, 2, 2)
[1, 4, 10, 22, 46]
```

### Rules

- With an empty list, the image comes back as it is, and the field is 1.
- The patterns may have different sizes, as in `[7, 3, 5]`. The order matters.
- `receptive_field` works out a whole number and runs no network.

### Hints

<details>
<summary>Hint 1: the row</summary>

What goes into the second block? Keep a single name for what has come out so far.

</details>

<details>
<summary>Hint 2: walk backward</summary>

Begin at the end with one number. How many numbers in front of the pooling does it depend on? If you need `r` numbers side by side behind a convolution, how many do you need in front of it?

</details>

<details>
<summary>Hint 3: the same for the pooling</summary>

If you need `r` numbers side by side behind the pooling, each of them stands for an area of its own. The areas do not overlap. Put both rules into a loop that starts with the last block.

</details>

## Theory

### Two rules, applied from the end

Ask how many numbers side by side are needed in front of a layer, if $r$ are needed behind it. Neighboring places of a pattern overlap in all but one pixel, so each further number costs one more:

$$r_{\text{in}} = r + (k - 1)$$

Areas of a pooling lie side by side, so each number costs a whole area:

$$r_{\text{in}} = r \cdot p$$

For blocks with $k = 3$ and $p = 2$, one block makes $2r + 2$ of $r$. Starting from 1 you get 4, 10, 22, 46. The pooling is what makes the field grow by a factor. Without it, each layer would only add 2.

## Explanation

The first function is a loop that overwrites `x`. The second walks the same way backward: the number of the last block is the starting point, and the image is where it ends.

You can also walk forward, and keep the distance in pixels between two neighboring numbers as a second variable. That is the form you find in most tables, and it gives the same results.

The field says what a number could depend on. How much it really does is another matter: pixels at the edge of the field are used by few of the paths, and those in the center by many, so the center counts far more.

This is the reason why networks from VGG on use small patterns only. Two layers with 3 by 3 see 5 by 5 pixels, with 18 weights in place of 25 for each pair of channels, and with a ReLU between them.

## Afterwards

<details>
<summary>How many pixels side by side does a number see behind two convolutions of size 3, without pooling?</summary>

It sees 5 of them. Each convolution adds $k - 1 = 2$ to the 1 that you start with.

</details>

<details>
<summary>What does a pooling of 2 do to the receptive field of the layers after it?</summary>

It doubles what they add. A step between two neighbors behind the pooling is a step of two pixels in front of it.

</details>
