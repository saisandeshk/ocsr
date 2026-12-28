---
name: lm-nf4-normalfloat
title: Sixteen numbers for a bell
tags: [quantization, fine-tuning]
difficulty: Advanced
---

## Statement

With four bits, a weight can have one of 16 values. Which ones? Evenly spaced ones waste most of them. The weights of a trained matrix lie around 0 like a bell, so nearly all of them share a few values in the middle, and the outer ones are hardly used. *NF4*, the format of QLoRA, puts the 16 values where the weights are: close together around 0, and further apart at the ends.

The places come from the normal distribution. `quantile(p)` is there for you: the number below which a share $p$ of a standard normal distribution lies, for $0 < p < 1$. So `quantile(0.5)` is 0.

- `nf4_levels()` returns the 16 levels as an array in increasing order:
  - eight above 0: `quantile(p)` for the first eight of nine evenly spaced shares $p$ from 0.9677083 down to 0.5,
  - 0 itself,
  - seven below 0: `-quantile(p)` for the first seven of eight evenly spaced shares from 0.9677083 down to 0.5,
  - and all of them divided by the largest, so that they reach from $-1$ to 1.
- `nf4_quantize(w, block)` takes weights $(n,)$, where $n$ is a multiple of `block`. Each piece of `block` weights in a row gets a *scale*, its largest absolute value. Divided by it, all weights lie between $-1$ and 1, and each one gets the number of the nearest level, 0 to 15. Return the numbers $(n,)$ as `np.uint8`, and the scales $(n / \text{block},)$.
- `nf4_dequantize(codes, scales, block)` returns the weights $(n,)$ that the numbers and scales stand for.

### Example

The levels, and the mean squared error for weights that lie like a bell. For comparison, 15 evenly spaced levels do the same.

```python
print(nf4_levels().round(3))
w = np.random.default_rng(0).normal(size=64 * 1000)
codes, scales = nf4_quantize(w, block=64)
print(f"{np.mean((nf4_dequantize(codes, scales, 64) - w) ** 2):.4f}")

scale = np.abs(w).reshape(-1, 64).max(axis=1, keepdims=True)
even = np.round(w.reshape(-1, 64) / scale * 7) / 7 * scale
print(f"{np.mean((even.ravel() - w) ** 2):.4f}")
```

```text output
[-1.    -0.696 -0.525 -0.395 -0.284 -0.185 -0.091  0.     0.08   0.161
  0.246  0.338  0.441  0.563  0.723  1.   ]
0.0085
0.0117
```

### Rules

- The levels are right to six digits after the point.
- A block of zeros has the scale 0, and all of its weights come back as 0. No warning about a division by 0 appears.
- If a weight lies exactly in the middle between two levels, either is fine.
- `w` is not changed.

### Hints

<details>
<summary>Hint 1: evenly spaced shares</summary>

`np.linspace(0.9677083, 0.5, 9)` gives nine numbers with both ends. Which one has to go, and which level would it be?

</details>

<details>
<summary>Hint 2: the nearest of sixteen</summary>

Give the weights a new last axis of length 1 and subtract all levels at once. The result has one distance for each weight and level. `argmin` over the last axis gives the number.

</details>

<details>
<summary>Hint 3: a scale for each block</summary>

`w.reshape(-1, block)` puts each block into a row. A scale of 0 must not be divided by. What can stand in its place, if the weights in the row are all 0 anyway?

</details>

## Theory

### Where the levels should be

If each level is to be used equally often, the levels have to be close together where many weights are. That is what quantiles do: between `quantile(0.5)` and `quantile(0.6)` lies as much of the bell as between `quantile(0.8)` and `quantile(0.9)`, although the second piece is nearly twice as wide.

In blocks of 64 normal weights, 15 evenly spaced levels give the middle one 15 % of all weights, and the outermost one 1 %. With NF4, the levels around 0 get 9 % each, and the outer ones 2 %.

### Why there is a zero

Sixteen quantiles placed evenly on both sides would have no level at 0. But a weight that is exactly 0 should stay it. Padding, masks and pruned weights rely on that. So one level is 0, and 15 are left for two sides: eight above, seven below.

## Explanation

The levels are the same for every matrix. Only the scale differs from block to block, so a block of 64 weights takes 32 bytes for the numbers and a few for the scale, instead of 256 as `float32`. Two numbers share a byte: `codes[::2] << 4 | codes[1::2]`.

The scale depends on a single weight, the largest one. If this is an outlier, all others are squeezed into the levels around 0. Small blocks keep the damage small.

NF4 is good for weights that lie like a bell and for nothing else. For evenly distributed numbers, evenly spaced levels are better by 40 %.

There is no arithmetic with these numbers. Before each multiplication, a block is turned back into floats by looking up its levels. So NF4 saves memory and no time. [LoRA](rl-alignment-qlora-quantized-lora) then trains two thin matrices beside the frozen weights in full precision.

## Afterwards

<details>
<summary>Why are the levels of NF4 closer together around 0?</summary>

Most weights lie there, as in a normal distribution. Levels at its quantiles are used about equally often, which makes the average error smaller.

</details>

<details>
<summary>What is stored for a block of weights in NF4?</summary>

A number of four bits for each weight, and one scale for the block: its largest absolute value. The table of levels is the same for all.

</details>
