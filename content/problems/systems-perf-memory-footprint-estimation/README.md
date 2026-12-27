---
name: systems-perf-memory-footprint-estimation
title: The largest batch that fits
tags: [performance, memory]
difficulty: Beginner
---

## Statement

`CUDA out of memory`, after twenty minutes of preparing the data. It could have been known before, with a pencil. The memory of a training step has two parts. One belongs to the model, whatever the batch is: the weights, a gradient for each weight, and what the optimizer remembers for each weight. The other one grows with the batch: everything that the forward pass has to keep for the way back.

Write

- `fixed_bytes(params, optimizer)`: the first part for `params` weights in 32 bits, that is, 4 bytes each. `optimizer` is `"sgd"` (remembers nothing), `"momentum"` (one number per weight) or `"adam"` (two).
- `largest_batch(memory, params, optimizer, kept, bytes_each=4)`: the largest number of examples per batch that fits into `memory` bytes. For one example, the forward pass keeps `kept` numbers with `bytes_each` bytes. If not even one example fits, return 0.

### Example

A model with 100 million weights that keeps 60 million numbers for each example, on a card with 24 GiB.

```python
card = 24 * 2**30
print(fixed_bytes(100_000_000, "adam") / 2**30)
print(largest_batch(card, 100_000_000, "adam", 60_000_000))
print(largest_batch(card, 100_000_000, "adam", 60_000_000, bytes_each=2))
print(largest_batch(card, 100_000_000, "sgd", 60_000_000))
```

```text output
1.4901161193847656
100
201
104
```

The optimizer hardly matters here. Keeping the numbers in 16 bits doubles the batch.

### Rules

- `memory`, `params` and `kept` are integers, and so are the results.
- All of `memory` may be used.
- An unknown optimizer is a `ValueError`.

### Hints

<details>
<summary>Hint 1: copies of the weights</summary>

Count how many numbers there are for each weight: itself, its gradient, and what the optimizer adds.

</details>

<details>
<summary>Hint 2: what is left</summary>

Subtract the fixed part from the memory. How often do the kept numbers of one example fit into the rest? And if the rest is negative?

</details>

## Theory

### What has to be kept, and why

For the way back through a layer, one needs what went into it: the gradient of a weight matrix is made of its input and the gradient of its output. So the forward pass keeps the inputs of nearly all layers until the backward pass has used them. For one example, that is a number for each unit of each layer. For a sequence, it is one for each unit, layer and token.

For small models with long inputs, this part is much larger than the model. For large language models on small batches, it is the other way round.

### Ways to fit more

| What | What it saves | What it costs |
| --- | --- | --- |
| 16 bits for the kept numbers | half of the second part | a bit of care with small gradients |
| [compute them again](systems-distributed-gradient-checkpointing) | most of the second part | about a third more time |
| smaller batches, and add up their gradients | as much as you want of the second part | the gradient is the same, and each step takes longer |
| another optimizer, or its numbers in 8 bits | some of the first part | depends |

## Explanation

Two copies for plain gradient descent, three with momentum, four with Adam: that is the first number to know about a model. 100 million weights are 1.5 GiB with Adam, and 7 billion are 104 GiB. That is why nobody fine-tunes such a model completely on a single card, and why one trains [thin matrices beside it](rl-alignment-lora-low-rank-adapters).

The real peak is higher than this estimate. Some room goes to buffers of the libraries, to gaps between the pieces, and to the loss itself. Leave 10 to 20 % free. And measure it once, with `torch.cuda.max_memory_allocated()`.

A gigabyte (GB) has $10^9$ bytes, a gibibyte (GiB) $2^{30}$, which is 7 % more. A card of "24 GB" has 24 GiB.

## Afterwards

<details>
<summary>How many numbers does training with Adam keep for each weight?</summary>

Four: the weight, its gradient, and two running means of the optimizer. In 32 bits, that is 16 bytes.

</details>

<details>
<summary>Which part of the memory grows with the batch, and why is it needed?</summary>

The inputs of the layers, which the forward pass keeps. The backward pass needs them to compute the gradients of the weights.

</details>
