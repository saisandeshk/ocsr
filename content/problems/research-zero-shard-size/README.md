---
name: research-zero-shard-size
title: A gradient leaves as soon as it is done
tags: [distributed, memory, zero]
difficulty: Beginner
---

## Statement

With stage 1 of ZeRO, [each GPU keeps a slice of the optimizer](systems-distributed-zero-optimizer-state-sharding), but still a whole gradient. Stage 2 asks: why keep the parts of the gradient that other GPUs need?

The backward pass goes through the layers from the last to the first. When the gradient of a layer is finished, the GPUs add up their gradients for this layer, and each keeps only its own shard of the sum. The rest is freed before the next layer begins. So at any time, a GPU holds one whole layer and the shards of the layers behind it.

Write two functions. `layers` is a list with the number of weights of each layer, in the order of the model, and `N` is the number of GPUs.

- `shard_size(total, N)`: how many numbers a shard has if `total` numbers are cut into `N` shards of equal size. If they do not divide evenly, the size is rounded up, and the last shards are filled up with zeros.
- `peak_gradient(layers, N)`: the largest number of gradient values that a GPU holds at any moment of the backward pass.

### Example

A table of embeddings with 1,000 weights and four layers with 96 each. Without shards, all 1,384 gradients are in memory at the end. The more GPUs there are, the closer the peak comes to the largest layer, and there it stops.

```python
layers = [1000, 96, 96, 96, 96]
for N in (1, 8, 96, 1000):
    print(N, sum(shard_size(n, N) for n in layers), peak_gradient(layers, N))
```

```text output
1 1384 1384
8 173 1048
96 15 1004
1000 5 1004
```

### Rules

- All numbers are whole and at least 1, and there is at least one layer. The results are of type `int`.
- Every layer is cut into shards on its own.
- While a layer is worked on, its whole gradient is in memory, and none of its shards yet.

### Hints

<details>
<summary>Hint 1: one moment</summary>

The backward pass is working on layer $i$. Which layers are done, and what is left of each of them?

</details>

<details>
<summary>Hint 2: a walk from the end</summary>

Go through the layers backward and carry along how much the finished ones have left behind. At each layer, compare.

</details>

## Theory

### What the formula leaves out

ZeRO's paper counts $2 / N$ bytes for the gradient of each 16-bit weight at stage 2. That is what stays after the pass. During the pass, one layer has to be there as a whole, because the GPU computes the gradient for its own examples, and this is a gradient for all weights of the layer. For a model of $L$ equal layers the peak is

$$\left(\frac{L - 1}{N} + 1\right) \cdot \text{layer}$$

With 80 layers on 8 GPUs, this is about 11 layers instead of 80. With 1,000 GPUs it is a little more than one. Beyond that, more GPUs save nothing here.

## Explanation

The order matters. With the large table at the beginning of the model, its gradient comes last, when all shards of the others are there already. At the end of the model, it would come first and meet an empty memory.

In practice, several gradients can be in memory at once: while the shards of one layer are still on their way, the next layer is being computed, so that [the network works beside the GPU](dist-communication-overlap). This costs one or two layers more and saves the waiting. And small layers are put together into one group, since an exchange for each tiny tensor would cost too much time.

The same walk, with the activations in it too, shows [the memory of a whole training step](research-fsdp-memory-per-rank).

## Afterwards

<details>
<summary>What does stage 2 of ZeRO add to stage 1?</summary>

The gradients are cut into shards as well. As soon as the gradient of a layer is finished, each GPU keeps only its shard of the sum.

</details>

<details>
<summary>A model has one very large layer. How small can the peak of the gradients get, with as many GPUs as you like?</summary>

No smaller than this layer. For a moment, each GPU has its gradient as a whole.

</details>
