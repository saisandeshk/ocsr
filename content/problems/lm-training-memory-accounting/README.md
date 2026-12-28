---
name: lm-training-memory-accounting
title: Where do the eighty gigabytes go?
tags: [memory, training, counting]
difficulty: Intermediate
---

## Statement

A model with 3 billion weights takes 6 GB in half precision. Training it on a card with 80 GB fails, out of memory. What fills the card? Four things: the weights, a gradient for each, what the optimizer remembers about each, and all the intermediate results that the way back will need. The last part is the one that people forget, and the only one that you can change with the size of the batch.

Take a usual training in mixed precision. For each weight, the card holds 4 bytes for the weight, 4 for the gradient and 8 for the optimizer. Intermediate results take 2 bytes for each number. In every block, for each token, these are kept:

| for | numbers |
| --- | --- |
| attention: its input, then queries, keys and values, then the result of all heads | $5d$ |
| the feed-forward part: its input, and two arrays of the inner width | $d + 2\, h$ |

- `kept_bytes(tokens, layers, width, hidden)` returns the bytes for the intermediate results of a batch with so many tokens in total.
- `training_memory(weights, tokens, layers, width, hidden)` returns a dict with the bytes for `"weights"`, `"gradients"`, `"optimizer"` and `"kept"`.
- `most_tokens(memory, weights, layers, width, hidden, recompute=False)` returns how many tokens fit into a batch, as an `int`. If not even one fits, return 0. With `recompute=True`, only the input of each block is kept, $d$ numbers for each token, and the rest is computed again on the way back. For the block that is being computed again, everything is there once more, so add the kept numbers of *one* block for each token.

### Example

The model from above, with batches of 8 texts of 4,096 tokens.

```python
shape = dict(layers=32, width=2560, hidden=10240)
parts = training_memory(3e9, tokens=8 * 4096, **shape)
print("  ".join(f"{name} {size / 1e9:.0f} GB" for name, size in parts.items()))
for recompute in (False, True):
    print(most_tokens(80e9, 3e9, **shape, recompute=recompute) // 4096, "texts")
```

```text output
weights 12 GB  gradients 12 GB  optimizer 24 GB  kept 75 GB
3 texts
33 texts
```

### Rules

- `weights` and `memory` can be floats. The number of tokens is a whole number.
- The sum of all four parts may be exactly as large as `memory`.

### Hints

<details>
<summary>Hint 1: what is fixed and what grows</summary>

Three of the four parts do not depend on the batch. What is left of the memory after them? How many bytes does one token take?

</details>

<details>
<summary>Hint 2: with recomputing</summary>

One token takes $L \cdot d$ numbers for the inputs of all blocks, and the full set for a single block. Everything else stays as it was.

</details>

## Theory

### Sixteen bytes for each weight

The factor 16 is worth remembering. A model that needs 2 bytes per weight for writing answers needs eight times as much for being trained, before the first token has come in. It is the reason why a card can run models that it could never train.

The optimizer has the largest part. Adam remembers two numbers for each weight, a mean of the gradients and one of their squares, both with 4 bytes. That is where most tricks begin: [spreading](dist-zero-memory-optimization) these numbers over several cards, or storing them with fewer bits.

### What recomputing buys

Without it, a token takes $L \cdot (6d + 2h)$ numbers. With it, $L \cdot d$ plus a single block. For 32 blocks and $h = 4d$, that is $448 d$ against $46 d$: nearly ten times as many tokens fit. The price is a second way forward through every block, so about a third more work: six operations for each weight become eight.

## Explanation

The table counts what a clever program keeps. It leaves out the weights of attention, one number for each pair of tokens, because current programs [never store them](txf-modern-flash-attention). If yours does, a text of 4,096 tokens with 32 heads adds a gigabyte for each block, and that explains most surprises.

A card also needs room that belongs to nobody: for the program itself, for pieces of memory between arrays that fit nothing. A few gigabytes should stay free.

If the batch is too small for good training, one does not need more memory. The gradients of several small batches can be [added up](txf-llmeng-gradient-accumulation) before a step.

## Afterwards

<details>
<summary>How many bytes for each weight does ordinary training with Adam need, before any data come in?</summary>

About 16: four for the weight, four for its gradient, and eight for the two numbers that Adam remembers.

</details>

<details>
<summary>What is kept in memory between the way forward and the way back, and how can one save it?</summary>

The inputs of all products in every block, for every token. One can keep only the input of each block and compute the rest again when it is needed. That costs about a third more time.

</details>
