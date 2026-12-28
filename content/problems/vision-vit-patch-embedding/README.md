---
name: vision-vit-patch-embedding
title: Pictures of any size in one batch
tags: [vision, transformers, convolution]
difficulty: Intermediate
---

## Statement

A model that looks at screenshots, receipts and photos cannot make all of them square. It takes each picture in its own shape, cuts it into [patches](vision-vit-patchify), and gets sentences of different lengths, as with texts. Two things have to be solved: a picture whose sides are no multiple of the patch, and a batch whose sentences are not equally long.

Every patch becomes a vector of $D$ numbers. As in PyTorch, the weights for it come as filters: `kernel` is $(D, C, p, p)$, and `bias` is $(D,)$. Number $d$ of a patch is the sum of all its pixels, each times the weight of filter $d$ in the same place, plus the bias of $d$.

- `patch_embedding(image, kernel, bias)` takes an image $(C, H, W)$ of any size and returns $(N, D)$, one row for each patch in the order of reading. If $H$ or $W$ is no multiple of $p$, the image is first filled up with zeros at the bottom and on the right, up to the next multiple.
- `embed_batch(images, kernel, bias)` takes a list of $B$ images and returns two arrays. The first is $(B, N_{\max}, D)$, where $N_{\max}$ is the length of the longest sentence, and shorter ones are filled up with zeros at the end. The second is $(B, N_{\max})$ and `True` where a real patch stands.

`patchify(image, p)` is there for you. It returns $(N, C p^2)$, and within each row, the pixels stand in the order channel, row, column.

### Example

A picture of 4 by 5 pixels has six patches of 2 by 2, of which two are partly filled up. The first filter adds up a patch, the second one finds its upper left pixel.

```python
kernel = np.array([[[[1.0, 1.0], [1.0, 1.0]]], [[[1.0, 0.0], [0.0, 0.0]]]])
image = np.arange(20.0).reshape(1, 4, 5)
print(patch_embedding(image, kernel, np.zeros(2)))
tokens, real = embed_batch([image, np.ones((1, 2, 2))], kernel, np.zeros(2))
print(tokens.shape, real.sum(axis=1))
```

```text output
[[12.  0.]
 [20.  2.]
 [13.  4.]
 [52. 10.]
 [60. 12.]
 [33. 14.]]
(2, 6, 2) [6 1]
```

### Rules

- A patch that contains at least one real pixel is a real patch.
- `patchify` accepts only sides that are multiples of $p$.
- All images have the same number of channels, and `images` has at least one.
- What is passed in is not changed.

### Hints

<details>
<summary>Hint 1: how much is missing</summary>

For a height of 5 and patches of 2, one row is missing. For a height of 4, none. In Python, `-H % p` gives exactly this number. `np.pad` takes a pair for each axis: how many before, and how many after.

</details>

<details>
<summary>Hint 2: filters as a matrix</summary>

Each filter has $C \cdot p \cdot p$ weights, and each row from `patchify` has as many pixels in the same order. So if you flatten each filter to a row, all sums together are one matrix product.

</details>

<details>
<summary>Hint 3: sentences of different lengths</summary>

Make the embedding of each picture first. Then you know the longest one. Start with zeros and `False`, and fill in the beginning of each row.

</details>

## Theory

### A convolution whose steps are as long as its filter

In nearly every program, this layer is written as `nn.Conv2d(C, D, kernel_size=p, stride=p)`. A [convolution](vision-conv-stride) moves its filter over the picture, and with a step of $p$, the places do not overlap: the filter stands once on each patch. What it computes there is the sum above. So this convolution and a linear layer on flattened patches are the same thing, with the same weights in another shape.

### Why a mask

The filled-up places have vectors like all others, zeros or not. Without a mask, attention would look at them, and the answer for a small picture would depend on how large its neighbors in the batch are. With the mask, their scores become $-\infty$ before the softmax, as for texts of different lengths.

## Explanation

Filling up inside of a patch and filling up the sentence are two different things. The first one adds black pixels, which the model sees. At the border of a picture that is harmless, and in training there are enough such patches to learn from. The second one is never seen.

The other way is to bring every picture to one size. That distorts wide ones and makes small print unreadable, which is why models that read documents take pictures as they are.

A batch of one large and many small pictures is mostly filler. Real programs sort by length, or put several small pictures into one row and let each see only itself, as with [packed texts](txf-llmeng-sequence-packing).

## Afterwards

<details>
<summary>Why is the first layer of a vision transformer often written as a convolution?</summary>

With a step as long as the filter, a convolution stands once on each patch and computes a weighted sum. That is a linear layer on the flattened patches, in a single call.

</details>

<details>
<summary>What is the mask for when pictures of different sizes share a batch?</summary>

It marks the real patches. Attention must not look at filler, or the result for one picture would depend on the others.

</details>
